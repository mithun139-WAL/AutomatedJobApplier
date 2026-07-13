import requests

url = "http://127.0.0.1:8000/api/v1/auth/login"
response = requests.post(url, json={"email": "test@example.com", "password": "password"})
print("Status code:", response.status_code)
print("Headers:", response.headers)
print("Cookies:", response.cookies.get_dict())
print("Text:", response.text)
