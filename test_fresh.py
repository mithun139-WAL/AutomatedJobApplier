import requests
import uuid

email = f"test_{uuid.uuid4().hex[:6]}@example.com"
url = "http://127.0.0.1:8000/api/v1/auth/sign-up"
response = requests.post(url, json={"full_name": "Test User", "email": email, "password": "password123"})
print("Signup Status:", response.status_code)

url = "http://127.0.0.1:8000/api/v1/auth/login"
response = requests.post(url, json={"email": email, "password": "password123"})
print("Login Status:", response.status_code)
print("Login Headers:", response.headers)
print("Login Cookies:", response.cookies.get_dict())
