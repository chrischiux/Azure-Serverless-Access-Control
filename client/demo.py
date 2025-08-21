import requests

url = 'http://cw-fun1.azurewebsites.net/api/authentication'

username = "chris"

for i in range(10):
    requests.get(url, params={"name": username}, timeout=10)