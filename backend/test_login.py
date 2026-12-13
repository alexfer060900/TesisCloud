import requests
import json

r = requests.post('http://127.0.0.1:8000/api/auth/login', json={'username': 'testjudge', 'password': 'test1234'})
print(f"Status: {r.status_code}")
print(f"Response: {r.text[:200]}")