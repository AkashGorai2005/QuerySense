
from getpass import getpass

from werkzeug.security import generate_password_hash
from app import create_app

app = create_app()
repo = app.extensions["ticket_repository"]

if type(repo).__name__ != "SupabaseRepository":
    raise SystemExit("ERROR: Switch STORAGE_BACKEND to supabase first.")

for role in ("customer", "admin"):
    email = f"{role}@example.test"

    if repo.find_user_by_email(email):
        print(f"{role} already exists. Skipping.")
        continue

    print(f"\nCreating {role} account")
    password = getpass("Enter new password (12+ characters): ")
    confirm = getpass("Confirm password: ")

    if len(password) < 12:
        print(f"Password too short! Received {len(password)} characters.")
        continue

    if password != confirm:
        print("Passwords do not match!")
        print(f"First entry: {len(password)} characters")
        print(f"Confirmation: {len(confirm)} characters")
        continue

    user = repo.create_user(
        email,
        generate_password_hash(password),
        role
    )

    print(f"Created {role} with ID {user['id']}")

print("\nDatabase account setup finished.")
