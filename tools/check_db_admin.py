
from getpass import getpass
from app import create_app

app = create_app()
client = app.test_client()

# Step 1: Admin login
password = getpass("Enter admin password: ")

login = client.post(
    "/api/auth/login",
    json={
        "email": "admin@example.test",
        "password": password,
    },
)

print("Admin login HTTP status:", login.status_code)

if login.status_code != 200:
    print("Login failed:", login.get_json())
    raise SystemExit(1)

print("Admin login successful!")

# Step 2: Extract authentication token
login_data = login.get_json() or {}

token = login_data.get("access_token") or login_data.get("token")

if not token and isinstance(login_data.get("data"), dict):
    token = login_data["data"].get("access_token")

if not token:
    raise SystemExit("JWT token not found in login response.")

# Step 3: Update ticket #3
response = client.patch(
    "/api/admin/tickets/3",
    headers={
        "Authorization": f"Bearer {token}"
    },
    json={
        "status": "In Progress"
    },
)

print("Ticket update HTTP status:", response.status_code)
print("Response:", response.get_json())

if response.status_code == 200:
    print("Admin ticket update successful!")
else:
    print("Admin ticket update needs investigation.")
