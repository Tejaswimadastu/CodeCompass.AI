import os
import ast
import time
import zipfile
import shutil
import re
import httpx
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile
from app.config import settings
from app.models.repository import Repository
from app.models.user import User

class RepositoryService:
    
    @staticmethod
    def _ensure_upload_dir() -> str:
        upload_path = os.path.abspath(settings.UPLOAD_DIR)
        os.makedirs(upload_path, exist_ok=True)
        return upload_path

    @staticmethod
    def resolve_extracted_path(extracted_path: Optional[str]) -> Optional[Path]:
        """Resolve a repository's extracted directory, falling back to UPLOAD_DIR if moved."""
        if not extracted_path:
            return None
        direct = Path(extracted_path).resolve()
        if direct.is_dir():
            return direct

        parts = Path(extracted_path.replace("\\", "/")).parts
        lowered = [part.casefold() for part in parts]
        if "uploads" in lowered:
            upload_idx = len(lowered) - 1 - lowered[::-1].index("uploads")
            relative_parts = parts[upload_idx + 1:]
            if relative_parts:
                upload_root = Path(settings.UPLOAD_DIR).resolve()
                candidate = upload_root.joinpath(*relative_parts).resolve()
                try:
                    candidate.relative_to(upload_root)
                except ValueError:
                    return None
                if candidate.is_dir():
                    return candidate
        return None

    @staticmethod
    def upload_and_extract_repository(file: UploadFile, current_user: User, db: Session) -> Repository:
        if not file.filename.endswith(".zip"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only ZIP files are supported."
            )

        base_upload_dir = RepositoryService._ensure_upload_dir()
        timestamp = int(time.time())
        
        # Determine clean repository name
        raw_name = os.path.splitext(file.filename)[0]
        repo_name = re.sub(r'[^a-zA-Z0-9_\- ]', '', raw_name).strip() or "Uploaded Repository"
        
        # Save ZIP file
        zip_filename = f"user_{current_user.id}_{timestamp}_{raw_name}.zip"
        zip_path = os.path.join(base_upload_dir, zip_filename)
        with open(zip_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Unique extraction directory
        extract_folder_name = f"user_{current_user.id}_{timestamp}_{raw_name}"
        extract_dir = os.path.join(base_upload_dir, extract_folder_name)
        
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir, ignore_errors=True)
        os.makedirs(extract_dir, exist_ok=True)

        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except zipfile.BadZipFile:
            if os.path.exists(zip_path):
                os.remove(zip_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted ZIP file."
            )

        # Handle top-level single directory wrapper inside ZIP if present
        extracted_items = [i for i in os.listdir(extract_dir) if not i.startswith('.')]
        target_dir = extract_dir
        if len(extracted_items) == 1 and os.path.isdir(os.path.join(extract_dir, extracted_items[0])):
            target_dir = os.path.join(extract_dir, extracted_items[0])

        # Create database record
        db_repo = Repository(
            user_id=current_user.id,
            repository_name=repo_name,
            status="extracted",
            extracted_path=target_dir
        )
        db.add(db_repo)
        db.commit()
        db.refresh(db_repo)

        # Scan repository and extract metadata
        RepositoryService.scan_repository(db_repo.id, db)
        RepositoryService.extract_python_metadata(db_repo.id, db)

        db.refresh(db_repo)
        return db_repo

    @staticmethod
    def upload_github_repository(github_url: str, current_user: User, db: Session) -> Repository:
        url = github_url.strip()
        if not url:
            raise HTTPException(status_code=400, detail="GitHub repository URL is required.")

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        match = re.search(r'github\.com/([^/]+)/([^/\.\s\?#]+)', url)
        if not match:
            raise HTTPException(
                status_code=400,
                detail="Invalid GitHub URL format. Example: https://github.com/owner/repository"
            )

        owner = match.group(1)
        repo_slug = match.group(2)
        if repo_slug.endswith('.git'):
            repo_slug = repo_slug[:-4]

        # Download ZIP from GitHub zipball API
        zipball_url = f"https://api.github.com/repos/{owner}/{repo_slug}/zipball"
        base_upload_dir = RepositoryService._ensure_upload_dir()
        timestamp = int(time.time())

        raw_name = f"{owner}_{repo_slug}"
        zip_filename = f"user_{current_user.id}_{timestamp}_{raw_name}.zip"
        zip_path = os.path.join(base_upload_dir, zip_filename)

        try:
            with httpx.Client(follow_redirects=True, timeout=60.0) as client:
                res = client.get(zipball_url, headers={"User-Agent": "CodeCompassAI"})
                if res.status_code == 404:
                    raise HTTPException(
                        status_code=404,
                        detail=f"GitHub repository '{owner}/{repo_slug}' was not found or is private."
                    )
                elif res.status_code != 200:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Failed to fetch repository from GitHub (HTTP {res.status_code})."
                    )

                with open(zip_path, "wb") as f:
                    f.write(res.content)
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=(
                    "GitHub took too long to respond. Check your connection and try again, "
                    "or download the repository as a ZIP and upload it here."
                ),
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "The connection to GitHub was interrupted. Check your network, proxy, "
                    "or firewall settings and try again. You can also download the repository "
                    "as a ZIP from GitHub and upload it here."
                ),
            ) from exc

        # Extract ZIP file
        extract_folder_name = f"user_{current_user.id}_{timestamp}_{raw_name}"
        extract_dir = os.path.join(base_upload_dir, extract_folder_name)

        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir, ignore_errors=True)
        os.makedirs(extract_dir, exist_ok=True)

        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except zipfile.BadZipFile:
            if os.path.exists(zip_path):
                os.remove(zip_path)
            raise HTTPException(
                status_code=400,
                detail="Downloaded GitHub archive is corrupted or invalid."
            )

        # Determine target directory (handling single top-level folder wrapper)
        extracted_items = [i for i in os.listdir(extract_dir) if not i.startswith('.')]
        target_dir = extract_dir
        if len(extracted_items) == 1 and os.path.isdir(os.path.join(extract_dir, extracted_items[0])):
            target_dir = os.path.join(extract_dir, extracted_items[0])

        repo_display_name = f"{owner}/{repo_slug}"

        db_repo = Repository(
            user_id=current_user.id,
            repository_name=repo_display_name,
            status="extracted",
            extracted_path=target_dir
        )
        db.add(db_repo)
        db.commit()
        db.refresh(db_repo)

        RepositoryService.scan_repository(db_repo.id, db)
        RepositoryService.extract_python_metadata(db_repo.id, db)

        db.refresh(db_repo)
        return db_repo

    @staticmethod
    def scan_repository(repo_id: int, db: Session) -> Repository:
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        root_path = RepositoryService.resolve_extracted_path(repo.extracted_path if repo else None)
        if not repo or not root_path:
            raise HTTPException(status_code=404, detail="Repository not found or directory missing")
        extracted_root = str(root_path)

        total_files = 0
        total_folders = 0
        python_files = 0
        java_files = 0
        javascript_files = 0
        react_files = 0

        # Ignored directories
        ignore_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', 'dist', 'build', '.idea', '.vscode'}

        for root, dirs, files in os.walk(extracted_root):
            dirs[:] = [d for d in dirs if d not in ignore_dirs and not d.startswith('.')]
            total_folders += len(dirs)

            for file_name in files:
                if file_name.startswith('.'):
                    continue
                
                total_files += 1
                ext = os.path.splitext(file_name)[1].lower()

                if ext == '.py':
                    python_files += 1
                elif ext == '.java':
                    java_files += 1
                elif ext in ['.js', '.jsx', '.ts', '.tsx']:
                    javascript_files += 1
                    if ext in ['.jsx', '.tsx']:
                        react_files += 1
                    else:
                        # Check for react import in js/ts file
                        try:
                            file_path = os.path.join(root, file_name)
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read(500)
                                if 'import React' in content or 'from "react"' in content or "from 'react'" in content:
                                    react_files += 1
                        except Exception:
                            pass

        repo.total_files = total_files
        repo.total_folders = total_folders
        repo.python_files = python_files
        repo.java_files = java_files
        repo.javascript_files = javascript_files
        repo.react_files = react_files
        repo.status = "scanned"

        db.commit()
        db.refresh(repo)
        return repo

    @staticmethod
    def extract_python_metadata(repo_id: int, db: Session) -> Dict[str, Any]:
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        root_path = RepositoryService.resolve_extracted_path(repo.extracted_path if repo else None)
        if not repo or not root_path:
            raise HTTPException(status_code=404, detail="Repository path not found")
        extracted_root = str(root_path)

        ast_results = []
        ignore_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv'}

        for root, dirs, files in os.walk(extracted_root):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            for file_name in files:
                if file_name.endswith('.py'):
                    full_path = os.path.join(root, file_name)
                    rel_path = os.path.relpath(full_path, extracted_root).replace('\\', '/')
                    
                    try:
                        with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                            code = f.read()
                        
                        parsed = ast.parse(code, filename=file_name)
                        
                        functions = []
                        classes = []
                        imports = []

                        for node in ast.walk(parsed):
                            # Imports
                            if isinstance(node, ast.Import):
                                for alias in node.names:
                                    imports.append(alias.name)
                            elif isinstance(node, ast.ImportFrom):
                                module = node.module or ""
                                for alias in node.names:
                                    imports.append(f"{module}.{alias.name}" if module else alias.name)

                            # Top-level & module functions
                            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                doc = ast.get_docstring(node)
                                functions.append({
                                    "name": node.name,
                                    "start_line": getattr(node, 'lineno', 1),
                                    "end_line": getattr(node, 'end_lineno', getattr(node, 'lineno', 1)),
                                    "file_name": rel_path,
                                    "docstring": doc or ""
                                })

                            # Classes
                            elif isinstance(node, ast.ClassDef):
                                doc = ast.get_docstring(node)
                                class_methods = []
                                for item in node.body:
                                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                        m_doc = ast.get_docstring(item)
                                        class_methods.append({
                                            "name": item.name,
                                            "start_line": getattr(item, 'lineno', 1),
                                            "end_line": getattr(item, 'end_lineno', getattr(item, 'lineno', 1)),
                                            "file_name": rel_path,
                                            "docstring": m_doc or ""
                                        })

                                classes.append({
                                    "name": node.name,
                                    "start_line": getattr(node, 'lineno', 1),
                                    "end_line": getattr(node, 'end_lineno', getattr(node, 'lineno', 1)),
                                    "file_name": rel_path,
                                    "docstring": doc or "",
                                    "methods": class_methods
                                })

                        ast_results.append({
                            "file_name": rel_path,
                            "functions": functions,
                            "classes": classes,
                            "imports": list(set(imports))
                        })

                    except Exception as e:
                        continue

        repo.ast_metadata = ast_results
        db.commit()
        db.refresh(repo)
        return {"file_count": len(ast_results), "metadata": ast_results}

    @staticmethod
    def get_file_tree(repo_id: int, user_id: int, db: Session) -> Dict[str, Any]:
        repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == user_id).first()
        root_path = RepositoryService.resolve_extracted_path(repo.extracted_path if repo else None)
        if not repo or not root_path:
            raise HTTPException(status_code=404, detail="Repository directory missing")

        ignore_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv'}

        def build_tree(current_dir: str, rel_prefix: str = "") -> List[Dict[str, Any]]:
            tree = []
            try:
                entries = sorted(os.listdir(current_dir))
            except Exception:
                return tree

            folders = []
            files = []

            for entry in entries:
                if entry in ignore_dirs or entry.startswith('.'):
                    continue
                
                full_path = os.path.join(current_dir, entry)
                rel_path = f"{rel_prefix}/{entry}" if rel_prefix else entry
                
                if os.path.isdir(full_path):
                    children = build_tree(full_path, rel_path)
                    folders.append({
                        "name": entry,
                        "path": rel_path,
                        "type": "folder",
                        "children": children
                    })
                else:
                    ext = os.path.splitext(entry)[1].lower()
                    lang_map = {
                        '.py': 'python',
                        '.java': 'java',
                        '.js': 'javascript',
                        '.jsx': 'react',
                        '.ts': 'typescript',
                        '.tsx': 'react',
                        '.html': 'html',
                        '.css': 'css',
                        '.json': 'json',
                        '.md': 'markdown'
                    }
                    size = os.path.getsize(full_path) if os.path.exists(full_path) else 0
                    files.append({
                        "name": entry,
                        "path": rel_path,
                        "type": "file",
                        "size": size,
                        "language": lang_map.get(ext, 'text')
                    })
            
            return folders + files

        nodes = build_tree(str(root_path))
        return {
            "repository": repo.repository_name,
            "tree": nodes
        }

    @staticmethod
    def get_file_content(repo_id: int, file_path: str, user_id: int, db: Session) -> Dict[str, Any]:
        repo = db.query(Repository).filter(Repository.id == repo_id, Repository.user_id == user_id).first()
        repo_root = RepositoryService.resolve_extracted_path(repo.extracted_path if repo else None)
        if not repo or not repo_root:
            raise HTTPException(status_code=404, detail="Repository not found")
        relative_path = Path(file_path)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise HTTPException(status_code=400, detail="Invalid file path")

        try:
            full_path = (repo_root / relative_path).resolve(strict=True)
            full_path.relative_to(repo_root)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid file path")
        except OSError:
            raise HTTPException(status_code=404, detail="File not found")

        if not full_path.is_file():
            raise HTTPException(status_code=404, detail="File not found")

        try:
            with full_path.open('r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            return {"file_name": full_path.name, "path": file_path, "content": content}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")

    @staticmethod
    def get_dashboard_stats(user_id: int, db: Session) -> Dict[str, Any]:
        repos = db.query(Repository).filter(Repository.user_id == user_id).all()
        
        total_repositories = len(repos)
        total_files = sum(r.total_files for r in repos)
        total_folders = sum(r.total_folders for r in repos)
        
        total_functions = 0
        total_classes = 0

        language_breakdown = {
            "python": 0,
            "javascript": 0,
            "java": 0,
            "react": 0,
            "other": 0
        }

        for r in repos:
            language_breakdown["python"] += r.python_files
            language_breakdown["javascript"] += r.javascript_files
            language_breakdown["java"] += r.java_files
            language_breakdown["react"] += r.react_files
            
            other = r.total_files - (r.python_files + r.javascript_files + r.java_files)
            if other > 0:
                language_breakdown["other"] += other

            if r.ast_metadata:
                for file_meta in r.ast_metadata:
                    total_functions += len(file_meta.get("functions", []))
                    total_classes += len(file_meta.get("classes", []))
                    for cl in file_meta.get("classes", []):
                        total_functions += len(cl.get("methods", []))

        return {
            "total_repositories": total_repositories,
            "total_files": total_files,
            "total_folders": total_folders,
            "total_functions": total_functions,
            "total_classes": total_classes,
            "language_breakdown": language_breakdown
        }
