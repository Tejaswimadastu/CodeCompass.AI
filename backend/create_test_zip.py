import os
import zipfile

def create_sample_zip():
    os.makedirs("test_sample", exist_ok=True)
    os.makedirs("test_sample/backend", exist_ok=True)
    os.makedirs("test_sample/frontend", exist_ok=True)

    with open("test_sample/backend/auth.py", "w") as f:
        f.write('''import os

class AuthHandler:
    """Class handling user authentication and token verification."""
    def __init__(self, secret: str):
        self.secret = secret

    def authenticate_user(self, username, password):
        """Authenticates user credentials."""
        if username == "admin":
            return True
        return False

def generate_jwt_token(user_id: int):
    """Generates a signed JWT token."""
    return f"token_{user_id}"
''')

    with open("test_sample/backend/database.py", "w") as f:
        f.write('''import sqlite3

def connect_db():
    """Establishes database connection."""
    return sqlite3.connect("app.db")
''')

    with open("test_sample/frontend/Login.jsx", "w") as f:
        f.write('''import React from 'react';
export const Login = () => {
  return <div>Login Form</div>;
};
''')

    with open("test_sample/README.md", "w") as f:
        f.write('# Sample Project\nThis is a test repository for CodeCompass AI.')

    zip_filename = "sample_project.zip"
    with zipfile.ZipFile(zip_filename, 'w') as zipf:
        for root, _, files in os.walk("test_sample"):
            for file in files:
                full_p = os.path.join(root, file)
                rel_p = os.path.relpath(full_p, "test_sample")
                zipf.write(full_p, rel_p)

    print(f"Created {zip_filename} successfully!")

if __name__ == "__main__":
    create_sample_zip()
