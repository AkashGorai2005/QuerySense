
from getpass import getpass
from app import create_app

app = create_app()
client = app.test_client()

# Test 1: Access ticket without login
response = client.get("/api/tickets/3")

print("Test 1 - No authentication")
print("HTTP status:", response.status_code)
print("PASS" if response.status_code == 401 else "FAIL")

# Customer login
password = getpass("\nEnter customer password: ")

login = client.post(
    "/api/auth/login",
    json={
        "email": "customer@example.test",
        "password": password,
    },
)

if login.status_code != 200:
    raise SystemExit("Customer login failed.")

data = login.get_json() or {}
token = data.get("access_token") or data.get("token")

if not token and isinstance(data.get("data"), dict):
    token = data["data"].get("access_token")

if not token:
    raise SystemExit("JWT token not found.")

headers = {"Authorization": f"Bearer {token}"}

# Test 2: Customer tries admin action
response = client.patch(
    "/api/admin/tickets/3",
    headers=headers,
    json={"status": "In Progress"},
)

print("\nTest 2 - Customer attempts admin action")
print("HTTP status:", response.status_code)
print("PASS" if response.status_code == 403 else "FAIL")

print("\nSecurity tests finished.")
