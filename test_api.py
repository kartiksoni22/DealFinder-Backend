import requests
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("RAPID_API_KEY")

url = "https://real-time-amazon-data.p.rapidapi.com/search"
querystring = {"query": "iphone 15", "page": "1", "country": "IN"}
headers = {
    "x-rapidapi-key": API_KEY,
    "x-rapidapi-host": "real-time-amazon-data.p.rapidapi.com"
}

response = requests.get(url, headers=headers, params=querystring)
print(f"Status Code: {response.status_code}")
print(f"Response Body: {response.text}")