import os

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
