import hashlib
import json
import os
import re
import tempfile
import threading
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models.repository import Repository
from app.services.repository_service import RepositoryService


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MAX_FILE_BYTES = 1_000_000
MAX_CHUNK_CHARS = 1800
CHUNK_OVERLAP_LINES = 6
SUPPORTED_EXTENSIONS = {
    ".c", ".cc", ".cpp", ".cs", ".css", ".go", ".h", ".hpp", ".html",
    ".java", ".js", ".jsx", ".json", ".kt", ".md", ".php", ".py",
    ".rb", ".rs", ".scala", ".sh", ".sql", ".swift", ".toml", ".ts",
    ".tsx", ".xml", ".yaml", ".yml",
}
IGNORED_DIRECTORIES = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".next", ".nuxt",
    ".turbo", "dist", "build", "coverage", "htmlcov", "target", "out",
    "generated", "gen", "vendor",
}
IGNORED_FILENAMES = {
    ".env", ".npmrc", ".pypirc", "credentials", "credentials.json",
    "secrets.json", "id_rsa", "id_ed25519", "package-lock.json",
    "npm-shrinkwrap.json", "pnpm-lock.yaml", "bun.lockb",
}
SENSITIVE_EXTENSIONS = {".der", ".key", ".keystore", ".p12", ".pem", ".pfx"}
SECRET_NAME = (
    r"\b[A-Za-z0-9_-]*?(?:api[_-]?key|(?:jwt|client|app|auth|session)?[_-]?secret(?:[_-]?key)?|"
    r"(?:access|refresh|auth)[_-]?token|token|password|passwd|authorization|private[_-]?key|"
    r"(?:database|db)[_-]?url|connection[_-]?string|dsn)[A-Za-z0-9_-]*\b"
)
SECRET_ASSIGNMENT = re.compile(
    rf"(?i)({SECRET_NAME}\s*['\"]?\s*\]?\s*[:=]\s*)(['\"])(.+?)\2"
)
UNQUOTED_SECRET_ASSIGNMENT = re.compile(
    rf"(?im)({SECRET_NAME}\s*['\"]?\s*\]?\s*[:=]\s*)(?!['\"])([^\s,;#}}]+)"
)
URL_CREDENTIALS = re.compile(r"(?i)([a-z][a-z0-9+.-]*://[^:/@\s]+:)([^@\s]+)(@)")
PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)
JWT_TOKEN = re.compile(
    r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"
)
KNOWN_TOKEN = re.compile(
    r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|"
    r"glpat-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|sk[-_]live_[A-Za-z0-9]{10,}|"
    r"sk-[A-Za-z0-9]{20,})\b"
)


@lru_cache(maxsize=1)
def _embedding_model():
    try:
        os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "90")
        os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "15")
        from huggingface_hub import snapshot_download
        from sentence_transformers import SentenceTransformer

        try:
            model_path = snapshot_download(MODEL_NAME, local_files_only=True)
            local_files_only = True
        except Exception:
            model_path = MODEL_NAME
            local_files_only = False
        return SentenceTransformer(model_path, device="cpu", local_files_only=local_files_only)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "The semantic search model could not be loaded. Install the backend "
                "requirements and ensure the model can be downloaded or is cached locally."
            ),
        ) from exc


def _faiss_module():
    try:
        import faiss
        return faiss
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="FAISS is unavailable. Install the backend requirements to use semantic search.",
        ) from exc


class SemanticSearchService:
    _index_lock = threading.Lock()
    _chat_stop_words = {
        "a", "an", "and", "are", "about", "can", "could", "did", "do", "does",
        "explain", "find", "for", "give", "has", "have", "here", "how", "in",
        "is", "it", "look", "me", "of", "on", "or", "please", "should", "show",
        "tell", "the", "there", "this", "to", "using", "used", "what", "where",
        "which", "who", "with", "work", "works", "working", "would",
    }
    _chat_synonyms = {
        "auth": {"authentication", "authorize", "authorization", "jwt", "login", "token", "password", "user"},
        "authentication": {"auth", "jwt", "login", "token", "password", "oauth", "security"},
        "authenticate": {"auth", "authentication", "jwt", "login", "token", "password"},
        "login": {"auth", "authentication", "jwt", "password", "token", "user"},
        "database": {"db", "sql", "sqlite", "postgres", "postgresql", "sqlalchemy", "dao", "model", "models", "supabase"},
        "db": {"database", "sql", "sqlite", "postgres", "sqlalchemy", "dao", "model", "models"},
        "endpoint": {"endpoints", "route", "routes", "router", "api", "fastapi", "flask"},
        "endpoints": {"endpoint", "route", "routes", "router", "api"},
        "route": {"routes", "router", "endpoint", "endpoints", "api"},
        "routes": {"route", "router", "endpoint", "endpoints", "api"},
        "api": {"router", "route", "routes", "endpoint", "endpoints", "service", "services"},
        "feature": {"routes", "services", "components", "pages", "app", "main"},
        "install": {"installation", "requirements", "package", "setup", "readme", "run"},
        "setup": {"install", "installation", "config", "requirements", "package", "readme"},
        "run": {"main", "app", "uvicorn", "start", "cli", "readme"},
        "test": {"tests", "unittest", "pytest", "testing"},
        "frontend": {"react", "jsx", "tsx", "html", "css", "components", "pages", "ui"},
        "backend": {"api", "server", "routes", "services", "dao", "app", "main"},
        "schedule": {"scheduler", "apscheduler", "cron", "reminder", "reminders", "backgroundscheduler"},
        "scheduled": {"schedule", "scheduler", "apscheduler", "cron", "reminder", "reminders"},
        "scheduling": {"schedule", "scheduler", "apscheduler", "cron", "reminder", "reminders"},
        "scheduler": {"schedule", "apscheduler", "reminder", "reminders"},
    }
    _entry_point_names = {
        "main.py", "app.py", "server.py", "manage.py", "wsgi.py", "asgi.py",
        "index.js", "index.ts", "app.js", "app.jsx", "app.ts", "app.tsx",
        "main.jsx", "main.tsx",
    }
    _manifest_names = {
        "package.json", "requirements.txt", "pyproject.toml", "pom.xml",
        "build.gradle", "cargo.toml", "go.mod", "dockerfile",
    }

    @staticmethod
    def _get_repository(repo_id: int, user_id: int, db: Session) -> Repository:
        repo = db.query(Repository).filter(
            Repository.id == repo_id,
            Repository.user_id == user_id,
        ).first()
        if not repo or not repo.extracted_path:
            raise HTTPException(status_code=404, detail="Repository not found")

        root = RepositoryService.resolve_extracted_path(repo.extracted_path)
        if not root:
            raise HTTPException(status_code=404, detail="Repository directory is missing")
        return repo

    @staticmethod
    def _resolved_repo_root(repo: Repository) -> Path:
        root = RepositoryService.resolve_extracted_path(repo.extracted_path)
        if not root:
            raise HTTPException(status_code=404, detail="Repository directory is missing")
        return root

    @staticmethod
    def _index_directory(repo_id: int) -> Path:
        return Path(settings.SEMANTIC_INDEX_DIR).resolve() / f"repository_{repo_id}"

    @staticmethod
    def _should_skip_file(path: Path) -> bool:
        name = path.name.lower()
        suffix = path.suffix.lower()
        return (
            name.startswith(".")
            or suffix not in SUPPORTED_EXTENSIONS
            or suffix in SENSITIVE_EXTENSIONS
            or name in IGNORED_FILENAMES
            or name.endswith((
                ".min.js", ".min.css", ".map", ".lock", ".generated.js",
                ".generated.ts", ".generated.py", "_pb2.py", ".pb.go",
            ))
        )

    @classmethod
    def _read_repository_files(cls, root: Path) -> list[dict[str, str]]:
        root = root.resolve()
        files = []
        for current_dir, directories, filenames in os.walk(root, followlinks=False):
            current_path = Path(current_dir)
            directories[:] = [
                name for name in directories
                if not name.startswith(".")
                and name not in IGNORED_DIRECTORIES
                and not (current_path / name).is_symlink()
            ]

            for filename in sorted(filenames):
                file_path = current_path / filename
                if cls._should_skip_file(file_path) or file_path.is_symlink():
                    continue
                try:
                    resolved = file_path.resolve(strict=True)
                    relative_path = resolved.relative_to(root).as_posix()
                    if resolved.stat().st_size > MAX_FILE_BYTES:
                        continue
                    content_bytes = resolved.read_bytes()
                    if b"\0" in content_bytes:
                        continue
                    content = content_bytes.decode("utf-8")
                except (OSError, UnicodeDecodeError, ValueError):
                    continue

                files.append({
                    "relative_path": relative_path,
                    "content": content,
                })

        return sorted(files, key=lambda item: item["relative_path"].casefold())

    @staticmethod
    def _fingerprint(files: list[dict[str, str]]) -> str:
        digest = hashlib.sha256()
        for file in files:
            digest.update(file["relative_path"].encode("utf-8"))
            digest.update(b"\0")
            digest.update(file["content"].encode("utf-8"))
            digest.update(b"\0")
        return digest.hexdigest()

    @staticmethod
    def _redact_code(code: str) -> str:
        def redact_assignment(match: re.Match[str]) -> str:
            quote = match.group(2)
            return f"{match.group(1)}{quote}[REDACTED]{quote}"

        code = SECRET_ASSIGNMENT.sub(redact_assignment, code)
        code = UNQUOTED_SECRET_ASSIGNMENT.sub(
            lambda match: f"{match.group(1)}[REDACTED]",
            code,
        )
        code = URL_CREDENTIALS.sub(r"\1[REDACTED]\3", code)
        code = PRIVATE_KEY_BLOCK.sub("[REDACTED_PRIVATE_KEY]", code)
        code = JWT_TOKEN.sub("[REDACTED_JWT]", code)
        return KNOWN_TOKEN.sub("[REDACTED_TOKEN]", code)

    @classmethod
    def _make_chunks(
        cls,
        relative_path: str,
        content: str,
        symbol: str | None = None,
        kind: str = "code",
        start_line: int = 1,
        description: str | None = None,
    ) -> list[dict[str, Any]]:
        lines = content.splitlines()
        chunks = []
        cursor = 0

        while cursor < len(lines):
            line = lines[cursor]
            if len(line) > MAX_CHUNK_CHARS:
                for offset in range(0, len(line), MAX_CHUNK_CHARS):
                    snippet = cls._redact_code(line[offset:offset + MAX_CHUNK_CHARS])
                    if snippet.strip():
                        chunks.append(cls._chunk_record(
                            relative_path, snippet, start_line + cursor, start_line + cursor,
                            symbol, kind, description,
                        ))
                cursor += 1
                continue

            end = cursor
            character_count = 0
            while end < len(lines):
                next_size = len(lines[end]) + 1
                if end > cursor and character_count + next_size > MAX_CHUNK_CHARS:
                    break
                character_count += next_size
                end += 1

            snippet = cls._redact_code("\n".join(lines[cursor:end]))
            if snippet.strip():
                chunks.append(cls._chunk_record(
                    relative_path,
                    snippet,
                    start_line + cursor,
                    start_line + end - 1,
                    symbol,
                    kind,
                    description,
                ))

            if end >= len(lines):
                break
            cursor = max(cursor + 1, end - CHUNK_OVERLAP_LINES)

        return chunks

    @classmethod
    def _chunk_record(
        cls,
        relative_path: str,
        code: str,
        start_line: int,
        end_line: int,
        symbol: str | None,
        kind: str,
        description: str | None = None,
    ) -> dict[str, Any]:
        if description:
            description = cls._redact_code(description)
        context = f"File: {relative_path}\n"
        if symbol:
            context += f"Symbol: {symbol}\n"
        if description:
            context += f"Description: {description}\n"
        return {
            "relative_path": relative_path,
            "file_name": Path(relative_path).name,
            "start_line": start_line,
            "end_line": end_line,
            "symbol": symbol,
            "kind": kind,
            "description": description,
            "snippet": code,
            "embedding_text": f"{context}Code:\n{code}",
        }

    @classmethod
    def _build_chunks(
        cls,
        files: list[dict[str, str]],
        ast_metadata: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        metadata_by_path = {
            entry.get("file_name"): entry
            for entry in (ast_metadata or [])
            if entry.get("file_name")
        }
        chunks = []

        for file in files:
            relative_path = file["relative_path"]
            content = file["content"]
            if Path(relative_path).suffix.lower() != ".py":
                chunks.extend(cls._make_chunks(relative_path, content))
                continue

            file_metadata = metadata_by_path.get(relative_path)
            if not file_metadata:
                chunks.extend(cls._make_chunks(relative_path, content))
                continue

            lines = content.splitlines()
            class_spans = []
            python_chunks = []
            seen_spans = set()

            for class_metadata in file_metadata.get("classes", []):
                class_start = int(class_metadata.get("start_line", 1))
                class_end = int(class_metadata.get("end_line", class_start))
                class_spans.append((class_start, class_end))
                span = (class_start, class_end, class_metadata.get("name"))
                if span not in seen_spans:
                    python_chunks.extend(cls._make_chunks(
                        relative_path,
                        "\n".join(lines[class_start - 1:class_end]),
                        symbol=class_metadata.get("name"),
                        kind="class",
                        start_line=class_start,
                        description=class_metadata.get("docstring"),
                    ))
                    seen_spans.add(span)

                for method in class_metadata.get("methods", []):
                    method_start = int(method.get("start_line", 1))
                    method_end = int(method.get("end_line", method_start))
                    method_symbol = f"{class_metadata.get('name')}.{method.get('name')}"
                    method_span = (method_start, method_end, method_symbol)
                    if method_span not in seen_spans:
                        python_chunks.extend(cls._make_chunks(
                            relative_path,
                            "\n".join(lines[method_start - 1:method_end]),
                            symbol=method_symbol,
                            kind="method",
                            start_line=method_start,
                            description=method.get("docstring"),
                        ))
                        seen_spans.add(method_span)

            for function in file_metadata.get("functions", []):
                function_start = int(function.get("start_line", 1))
                function_end = int(function.get("end_line", function_start))
                if any(start <= function_start and function_end <= end for start, end in class_spans):
                    continue
                function_span = (function_start, function_end, function.get("name"))
                if function_span in seen_spans:
                    continue
                python_chunks.extend(cls._make_chunks(
                    relative_path,
                    "\n".join(lines[function_start - 1:function_end]),
                    symbol=function.get("name"),
                    kind="function",
                    start_line=function_start,
                    description=function.get("docstring"),
                ))
                seen_spans.add(function_span)

            if python_chunks:
                chunks.extend(python_chunks)
            else:
                chunks.extend(cls._make_chunks(relative_path, content))

        for chunk in chunks:
            chunk.pop("embedding_text", None)
            context = f"File: {chunk['relative_path']}\n"
            if chunk.get("symbol"):
                context += f"Symbol: {chunk['symbol']}\n"
            if chunk.get("description"):
                context += f"Description: {chunk['description']}\n"
            chunk["embedding_text"] = f"{context}Code:\n{chunk['snippet']}"
        return chunks

    @staticmethod
    def _plain_language_answer(results: list[dict[str, Any]]) -> str:
        if not results:
            return "I couldn't find searchable code that matches this question."

        best_match = results[0]
        symbol = best_match.get("symbol")
        location = best_match["relative_path"]
        line_range = f"lines {best_match['start_line']}-{best_match['end_line']}"
        if symbol:
            answer = f"The strongest match is {symbol} in {location} ({line_range})."
        else:
            answer = f"The strongest match is in {location} ({line_range})."

        description = best_match.get("description")
        if description:
            answer += f" Its docstring says: {description.strip()}"
        else:
            answer += " The code below shows the matching implementation."

        other_matches = results[1:3]
        if other_matches:
            locations = ", ".join(
                f"{item.get('symbol') or item['file_name']} in {item['relative_path']}"
                for item in other_matches
            )
            answer += f" Other related sections: {locations}."
        return answer

    @classmethod
    def _normalized_chat_terms(cls, query: str) -> tuple[set[str], set[str]]:
        raw_terms = {
            term for term in re.findall(r"[a-z0-9]{2,}", query.casefold())
            if term not in cls._chat_stop_words
        }
        expanded_terms: set[str] = set()
        for term in raw_terms:
            if len(term) > 3 and term.endswith("s") and not term.endswith("ss"):
                expanded_terms.add(term[:-1])
            if len(term) > 4 and term.endswith("ed"):
                expanded_terms.add(term[:-1])
                expanded_terms.add(term[:-2])
            if len(term) > 5 and term.endswith("ing"):
                expanded_terms.add(term[:-3])
                expanded_terms.add(term[:-3] + "e")
            expanded_terms.update(cls._chat_synonyms.get(term, ()))
        expanded_terms -= raw_terms
        return raw_terms, expanded_terms

    @classmethod
    def retrieve_chat_context(
        cls,
        repo_id: int,
        user_id: int,
        query: str,
        top_k: int,
        db: Session,
    ) -> list[dict[str, Any]]:
        repo = cls._get_repository(repo_id, user_id, db)
        files = cls._read_repository_files(cls._resolved_repo_root(repo))
        chunks = cls._build_chunks(files, repo.ast_metadata or [])
        if not chunks:
            return []

        primary_terms, secondary_terms = cls._normalized_chat_terms(query)
        purpose_question = bool(re.search(
            r"\b(about|overview|purpose|summari[sz]e|what does this project|what is this project)\b",
            query,
            re.IGNORECASE,
        ))
        architecture_question = bool(re.search(
            r"\b(how (?:the |this )?(?:app|application|project|repo|repository|system|codebase) works?|"
            r"explain how|architecture|structure|add a new feature|where should i look)\b",
            query,
            re.IGNORECASE,
        ))

        ranked = []
        for chunk in chunks:
            path = chunk["relative_path"]
            path_lower = path.casefold()
            file_name_lower = Path(path).name.casefold()
            metadata_text = " ".join((
                path,
                chunk.get("symbol") or "",
                chunk.get("description") or "",
            )).casefold()
            snippet_text = chunk["snippet"].casefold()

            metadata_counts = Counter(re.findall(r"[a-z0-9]{2,}", metadata_text))
            snippet_counts = Counter(re.findall(r"[a-z0-9]{2,}", snippet_text))

            score = 0
            for term in primary_terms:
                if metadata_counts[term]:
                    score += 4 * min(metadata_counts[term], 2)
                if snippet_counts[term]:
                    score += min(snippet_counts[term], 4)

            for term in secondary_terms:
                if metadata_counts[term]:
                    score += 3
                elif snippet_counts[term]:
                    score += 1

            if purpose_question:
                if file_name_lower.startswith("readme"):
                    score += 10
                elif file_name_lower in cls._entry_point_names:
                    score += 7
                elif any(part in path_lower for part in ("route", "api/", "service", "logic", "cli/")):
                    score += 4
                elif file_name_lower in cls._manifest_names:
                    score += 3
            elif architecture_question:
                if file_name_lower in cls._entry_point_names:
                    score += 9
                elif any(part in path_lower for part in ("route", "api/", "service", "logic", "dao/", "model", "cli/", "components/", "pages/")):
                    score += 5
                elif file_name_lower in cls._manifest_names:
                    score += 4
                elif file_name_lower.startswith("readme"):
                    score += 3

            if score:
                ranked.append((score, chunk))

        if not ranked:
            # Fallback to representative repository files when query has no literal term hits.
            seen_files: set[str] = set()
            for chunk in chunks:
                path = chunk["relative_path"]
                if path in seen_files:
                    continue
                seen_files.add(path)
                file_name_lower = Path(path).name.casefold()
                fallback_score = 1
                if file_name_lower in cls._entry_point_names:
                    fallback_score = 9
                elif file_name_lower.startswith("readme"):
                    fallback_score = 5
                elif file_name_lower in cls._manifest_names:
                    fallback_score = 4
                ranked.append((fallback_score, chunk))

        ranked.sort(
            key=lambda item: (-item[0], item[1]["relative_path"].casefold(), item[1]["start_line"])
        )

        # Diversify results across files (at most 1 chunk per README and 2 per code file unless needed).
        selected: list[tuple[int, dict[str, Any]]] = []
        deferred: list[tuple[int, dict[str, Any]]] = []
        per_file_counts: Counter[str] = Counter()
        for item in ranked:
            path = item[1]["relative_path"]
            is_readme = Path(path).name.casefold().startswith("readme")
            limit_for_file = 1 if is_readme else 2
            if per_file_counts[path] < limit_for_file:
                selected.append(item)
                per_file_counts[path] += 1
            else:
                deferred.append(item)
            if len(selected) >= top_k:
                break
        if len(selected) < top_k:
            selected.extend(deferred[:top_k - len(selected)])

        results = []
        for score, chunk in selected[:top_k]:
            results.append({
                "file_name": chunk["file_name"],
                "relative_path": chunk["relative_path"],
                "snippet": chunk["snippet"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "symbol": chunk["symbol"],
                "kind": chunk["kind"],
                "description": chunk.get("description"),
                "score": float(score),
            })
        return results

    @staticmethod
    def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                json.dump(payload, temporary_file, ensure_ascii=False)
                temporary_path = Path(temporary_file.name)
            os.replace(temporary_path, path)
        finally:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink(missing_ok=True)

    @classmethod
    def _load_cached_index(
        cls,
        index_directory: Path,
        fingerprint: str,
    ) -> tuple[dict[str, Any], Any] | None:
        metadata_path = index_directory / "metadata.json"
        index_path = index_directory / "vectors.faiss"
        if not metadata_path.is_file():
            return None

        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata.get("fingerprint") != fingerprint or metadata.get("model") != MODEL_NAME:
                return None
            if not metadata.get("chunks"):
                return metadata, None
            if not index_path.is_file():
                return None
            index = _faiss_module().read_index(str(index_path))
            if index.ntotal != len(metadata.get("chunks", [])):
                return None
            return metadata, index
        except HTTPException:
            raise
        except Exception:
            return None

    @classmethod
    def _ensure_index(
        cls,
        repo: Repository,
        files: list[dict[str, str]],
    ) -> tuple[dict[str, Any], Any, bool]:
        fingerprint = cls._fingerprint(files)
        index_directory = cls._index_directory(repo.id)
        index_directory.mkdir(parents=True, exist_ok=True)

        with cls._index_lock:
            cached = cls._load_cached_index(index_directory, fingerprint)
            if cached:
                metadata, index = cached
                return metadata, index, False

            chunks = cls._build_chunks(files, repo.ast_metadata)
            metadata = {
                "model": MODEL_NAME,
                "fingerprint": fingerprint,
                "searchable_files": len(files),
                "chunks": chunks,
            }

            if chunks:
                try:
                    import numpy as np

                    model = _embedding_model()
                    embeddings = model.encode(
                        [chunk["embedding_text"] for chunk in chunks],
                        batch_size=32,
                        convert_to_numpy=True,
                        normalize_embeddings=True,
                        show_progress_bar=False,
                    )
                    embeddings = np.asarray(embeddings, dtype=np.float32)
                    index = _faiss_module().IndexFlatIP(embeddings.shape[1])
                    index.add(embeddings)
                except HTTPException:
                    raise
                except Exception as exc:
                    raise HTTPException(
                        status_code=503,
                        detail="Could not embed repository code. Check that the ML dependencies and model are available.",
                    ) from exc

                index_path = index_directory / "vectors.faiss"
                temporary_index = index_directory / "vectors.tmp.faiss"
                try:
                    _faiss_module().write_index(index, str(temporary_index))
                    os.replace(temporary_index, index_path)
                finally:
                    temporary_index.unlink(missing_ok=True)
            else:
                index = None
                (index_directory / "vectors.faiss").unlink(missing_ok=True)

            cls._write_json_atomic(index_directory / "metadata.json", metadata)
            return metadata, index, True

    @classmethod
    def index_repository(cls, repo_id: int, user_id: int, db: Session) -> dict[str, Any]:
        repo = cls._get_repository(repo_id, user_id, db)
        files = cls._read_repository_files(cls._resolved_repo_root(repo))
        metadata, _, reindexed = cls._ensure_index(repo, files)
        return {
            "repository_id": repo.id,
            "model": MODEL_NAME,
            "searchable_files": metadata["searchable_files"],
            "indexed_chunks": len(metadata["chunks"]),
            "reindexed": reindexed,
            "message": "Index is ready." if metadata["chunks"] else "No searchable code files were found.",
        }

    @classmethod
    def search_repository(
        cls,
        repo_id: int,
        user_id: int,
        query: str,
        top_k: int,
        db: Session,
    ) -> dict[str, Any]:
        query = query.strip()
        if not query:
            raise HTTPException(status_code=422, detail="Search query must not be empty.")
        if len(query) > 500:
            raise HTTPException(status_code=422, detail="Search query must be 500 characters or fewer.")

        repo = cls._get_repository(repo_id, user_id, db)
        files = cls._read_repository_files(cls._resolved_repo_root(repo))
        metadata, index, reindexed = cls._ensure_index(repo, files)
        chunks = metadata["chunks"]
        if not chunks or index is None:
            return {
                "repository_id": repo.id,
                "query": query,
                "indexed_chunks": 0,
                "reindexed": reindexed,
                "message": "No searchable code files were found in this repository.",
                "answer": "This repository has no supported text/code files to search.",
                "results": [],
            }

        try:
            import numpy as np

            query_embedding = _embedding_model().encode(
                [query],
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            query_embedding = np.asarray(query_embedding, dtype=np.float32)
            result_count = min(top_k, len(chunks))
            scores, positions = index.search(query_embedding, result_count)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Semantic search could not encode the query. Check the embedding model installation.",
            ) from exc

        results = []
        for score, position in zip(scores[0], positions[0]):
            if position < 0:
                continue
            chunk = chunks[int(position)]
            results.append({
                "file_name": chunk["file_name"],
                "relative_path": chunk["relative_path"],
                "snippet": chunk["snippet"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "symbol": chunk["symbol"],
                "kind": chunk["kind"],
                "description": chunk.get("description"),
                "score": float(score),
            })

        return {
            "repository_id": repo.id,
            "query": query,
            "indexed_chunks": len(chunks),
            "reindexed": reindexed,
            "message": None,
            "answer": cls._plain_language_answer(results),
            "results": results,
        }

    @classmethod
    def remove_repository_index(cls, repo_id: int) -> None:
        index_directory = cls._index_directory(repo_id)
        if index_directory.exists():
            import shutil

            shutil.rmtree(index_directory)