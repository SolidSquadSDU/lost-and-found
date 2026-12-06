"""Fake university directory. The real SDU SSO would own this data."""

ACCOUNTS = {
    "210103001": {"username": "student1", "first_name": "Aruzhan", "last_name": "Student", "email": "student1@sdu.edu.kz", "role": "student"},
    "210103002": {"username": "student2", "first_name": "Dias", "last_name": "Student", "email": "student2@sdu.edu.kz", "role": "student"},
    "T1001": {"username": "teacher1", "first_name": "Teacher", "last_name": "One", "email": "teacher1@sdu.edu.kz", "role": "teacher"},
    "S9001": {"username": "security1", "first_name": "Security", "last_name": "Desk", "email": "security1@sdu.edu.kz", "role": "security"},
    "A0001": {"username": "admin", "first_name": "System", "last_name": "Admin", "email": "admin@sdu.edu.kz", "role": "admin"},
}

# The fake SSO checks passwords; the Lost-and-Found app never sees or stores them (CON-1).
# Hash of the shared demo password (Django PBKDF2), so no plain password is in the code.
DEMO_PASSWORD_HASH = "pbkdf2_sha256$1500000$Ri0JEkMGLzLuHHYtyNrdAW$hCWLjgUbCWdl9wFJ4SWG+WmphyPpgqXxLlWU4pmzbu8="


def find_account(login):
    """Accept the university ID (e.g. 210103001) or the username (e.g. student1)."""
    login = login.strip()
    if login in ACCOUNTS:
        return ACCOUNTS[login]
    return next((acc for acc in ACCOUNTS.values() if acc["username"] == login.lower()), None)
