import requests

url = 'http://cw-fun1.azurewebsites.net/api/authentication'

names = ["david", "alex", "james", "michael", "john", "daniel", "joseph", "jacob", "ryan", "william", "anthony", "jonathan"]

for i in names:
    requests.get(url, params={"name": i}, timeout=10)