import os
import sys
import json

# Force local SQLite DB for test suite execution to bypass network DNS latency
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from fastapi.testclient import TestClient
from app.main import app

def run_tests():
    client = TestClient(app)

    print("\n--- 1. Testing User Registration (POST /api/auth/register) ---")
    reg_payload = {
        "name": "Tejaswi Madastu",
        "email": "tejaswi@codecompass.ai",
        "password": "supersecurepassword2026"
    }
    res = client.post("/api/auth/register", json=reg_payload)
    if res.status_code == 201:
        print("Registration Success:", res.json())
    elif res.status_code == 400:
        print("User already registered (expected on rerun):", res.json())
    else:
        print("Registration Error:", res.status_code, res.text)
        sys.exit(1)

    print("\n--- 2. Testing User Login (POST /api/auth/login) ---")
    login_payload = {
        "email": "tejaswi@codecompass.ai",
        "password": "supersecurepassword2026"
    }
    res = client.post("/api/auth/login", json=login_payload)
    assert res.status_code == 200, f"Login failed: {res.text}"
    token_data = res.json()
    token = token_data["access_token"]
    print("Login Success! JWT Bearer token acquired.")

    headers = {"Authorization": f"Bearer {token}"}

    print("\n--- 3. Testing Current User Profile (GET /api/auth/me) ---")
    res = client.get("/api/auth/me", headers=headers)
    assert res.status_code == 200, f"GET /me failed: {res.text}"
    print("Profile Verified:", res.json())

    print("\n--- 4. Testing Repository Upload & Extraction (POST /api/repository/upload) ---")
    zip_file_path = "sample_project.zip"
    with open(zip_file_path, "rb") as f:
        res = client.post("/api/repository/upload", files={"file": ("sample_project.zip", f, "application/zip")}, headers=headers)
    assert res.status_code == 201, f"Upload failed: {res.text}"
    upload_res = res.json()
    repo_id = upload_res["repository_id"]
    print("Upload & Extraction Result:", json.dumps(upload_res, indent=2))

    print("\n--- 4b. Testing GitHub Repository Link Import (POST /api/repository/github) ---")
    gh_payload = {"github_url": "https://github.com/pallets/flask"}
    res = client.post("/api/repository/github", json=gh_payload, headers=headers)
    assert res.status_code == 201, f"GitHub import failed: {res.text}"
    gh_res = res.json()
    print("GitHub Import Result:", json.dumps(gh_res, indent=2))

    print("\n--- 5. Testing Repository Explorer Tree (GET /api/repository/{id}/files) ---")
    res = client.get(f"/api/repository/{repo_id}/files", headers=headers)
    assert res.status_code == 200, f"Get file tree failed: {res.text}"
    tree_res = res.json()
    print("File Tree Structure:", json.dumps(tree_res, indent=2))

    print("\n--- 6. Testing Python AST Metadata (GET /api/repository/{id}/metadata) ---")
    res = client.get(f"/api/repository/{repo_id}/metadata", headers=headers)
    assert res.status_code == 200, f"Get metadata failed: {res.text}"
    ast_res = res.json()
    print("AST Metadata Result:", json.dumps(ast_res, indent=2))

    print("\n--- 7. Testing Repository Scanner (GET /api/repository/{id}/scan) ---")
    res = client.get(f"/api/repository/{repo_id}/scan", headers=headers)
    assert res.status_code == 200, f"Scan failed: {res.text}"
    scan_res = res.json()
    print("Scanner Metrics Result:", json.dumps(scan_res, indent=2))

    print("\n--- 8. Testing Dashboard Metrics (GET /api/dashboard/stats) ---")
    res = client.get("/api/dashboard/stats", headers=headers)
    assert res.status_code == 200, f"Dashboard stats failed: {res.text}"
    dashboard_res = res.json()
    print("Dashboard Aggregate Stats:", json.dumps(dashboard_res, indent=2))

    print("\n==================================================")
    print("ALL REVIEW-1 MODULE APIS PASSED empirical VERIFICATION!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
