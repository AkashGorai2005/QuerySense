
from getpass import getpass
from app import create_app

app = create_app()
client = app.test_client()

if type(app.extensions["ticket_repository"]).__name__ != "SupabaseRepository":
    raise SystemExit("Supabase storage is not active.")

# Customer login
password = getpass("Enter customer password: ")

login = client.post(
    "/api/auth/login",
    json={
        "email": "customer@example.test",
        "password": password,
    },
)

if login.status_code != 200:
    raise SystemExit(f"Login failed: HTTP {login.status_code}")

data = login.get_json() or {}
token = data.get("access_token") or data.get("token")

if not token and isinstance(data.get("data"), dict):
    token = data["data"].get("access_token")

if not token:
    raise SystemExit("Authentication token not found.")

headers = {"Authorization": f"Bearer {token}"}

# Test 1: Get ticket list
response = client.get("/api/tickets", headers=headers)

print("\n--- CUSTOMER TICKET LIST ---")
print("HTTP status:", response.status_code)
print("Response:", response.get_json())

# Test 2: Get ticket #3
response = client.get("/api/tickets/3", headers=headers)

print("\n--- TICKET #3 DETAILS ---")
print("HTTP status:", response.status_code)
print("Response:", response.get_json())
