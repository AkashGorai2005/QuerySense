
from getpass import getpass
from app import create_app

app = create_app()
client = app.test_client()

# Step 1: Customer login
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

login_data = login.get_json() or {}

token = login_data.get("access_token") or login_data.get("token")

if not token and isinstance(login_data.get("data"), dict):
    token = login_data["data"].get("access_token")

if not token:
    raise SystemExit(
        f"JWT token not found. Response fields: {list(login_data.keys())}"
    )

print("Customer login successful!")

# Step 2: Create a ticket
response = client.post(
    "/api/tickets",
    headers={
        "Authorization": f"Bearer {token}"
    },
    json={
        "subject": "Payment issue",
        "description": "My payment was deducted but my order was not confirmed.",
    },
)

print("Ticket creation HTTP status:", response.status_code)
print("Response:", response.get_json())
