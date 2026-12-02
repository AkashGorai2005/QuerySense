
from getpass import getpass
from app import create_app

app = create_app()
client = app.test_client()

email = "customer@example.test"
password = getpass("Enter customer password: ")

response = client.post(
    "/api/auth/login",
    json={
        "email": email,
        "password": password
    }
)

print("HTTP status:", response.status_code)

if response.status_code == 200:
    print("Customer login SUCCESSFUL!")
else:
    print("Customer login FAILED!")
    print("Response:", response.get_json())
