import requests

url = "http://localhost:8000/api/v1/resumes/upload"
# We need to authenticate. Since I don't have a session cookie, let me see if there's a mock token.
# Wait, I don't need to test the backend if the problem is in the frontend.
