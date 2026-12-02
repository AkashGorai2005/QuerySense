
from getpass import getpass

from werkzeug.security import generate_password_hash
from app import create_app

app = create_app()
repo = app.extensions["ticket_repository"]
client = app.test_client()

if type(repo).__name__ != "SupabaseRepository":
    raise SystemExit("Supabase storage is not active.")

email = "customer2@example.test"

# Create second customer if needed
existing = repo.find_user_by_email(email)

if existing is None:
    print("Creating second test customer")
    password = getpass("New password (12+ characters): ")
    confirm = getpass("Confirm password: ")

    if len(password) < 12 or password != confirm:
        raise SystemExit("Invalid password or mismatch.")

    repo.create_user(
        email,
        generate_password_hash(password),
        "customer"
    )
    print("Second customer created successfully!")
else:
    password = getpass("Enter second customer password: ")

# Login as second customer
login = client.post(
    "/api/auth/login",
    json={"email": email, "password": password}
)

if login.status_code != 200:
    raise SystemExit(f"Login failed: {login.status_code}")

data = login.get_json() or {}
token = data.get("access_token") or data.get("token")

if not token and isinstance(data.get("data"), dict):
    token = data["data"].get("access_token")

if not token:
    raise SystemExit("JWT token not found.")

headers = {"Authorization": f"Bearer {token}"}

# Test 1: Customer B lists their tickets
response = client.get("/api/tickets", headers=headers)
items = (response.get_json() or {}).get("items", [])

print("\nTest 1 - Customer B ticket list")
print("HTTP status:", response.status_code)

if response.status_code == 200 and isinstance(items, list):
    ids = [item.get("ticket_id") for item in items]
    print("PASS" if 3 not in ids else "FAIL")
else:
    print("FAIL")

# Test 2: Customer B requests Customer A's ticket
response = client.get("/api/tickets/3", headers=headers)

print("\nTest 2 - Access Customer A's ticket")
print("HTTP status:", response.status_code)

if response.status_code in (403, 404):
    print("PASS - Access denied")
else:
    print("FAIL - Unexpected response")
