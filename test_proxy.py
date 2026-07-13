import requests
import uuid

email = f"test_{uuid.uuid4().hex[:6]}@example.com"
url = "http://localhost:3000/api/v1/auth/sign-up"
requests.post(url, json={"full_name": "Test User", "email": email, "password": "password123"})

url = "http://localhost:3000/api/v1/auth/login"
response = requests.post(url, json={"email": email, "password": "password123"})
print("Proxy Login Headers:", response.headers.get("set-cookie"))
