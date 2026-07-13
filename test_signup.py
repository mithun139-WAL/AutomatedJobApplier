import requests

url = "http://127.0.0.1:8000/api/v1/auth/sign-up"
response = requests.post(url, json={"full_name": "Test User", "email": "test@example.com", "password": "password"})
print("Status code:", response.status_code)
print("Text:", response.text)

url = "http://127.0.0.1:8000/api/v1/auth/login"
response = requests.post(url, json={"email": "test@example.com", "password": "password"})
print("Login Status code:", response.status_code)
print("Login Headers:", response.headers)
print("Login Cookies:", response.cookies.get_dict())
print("Login Text:", response.text)

