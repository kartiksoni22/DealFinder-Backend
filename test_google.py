import os
import requests
from dotenv import load_dotenv

# Load the keys from .env
load_dotenv()
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

def test_google_shopping(query):
    print(f"🕵️‍♂️ Hunting Google Shopping for: '{query}'...")
    
    url = "https://serpapi.com/search"
    # Ye parameters Google ko batate hain ki humein India (gl=in) se shopping results chahiye
    params = {
        "engine": "google_shopping",
        "q": query,
        "gl": "in", 
        "hl": "en",
        "api_key": SERPAPI_KEY
    }
    
    try:
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            # Google apna data "shopping_results" ke andar bhejta hai
            results = data.get("shopping_results", [])
            
            print(f"✅ Success! Found {len(results)} results.\n")
            print("--- TOP 3 NON-AMAZON DEALS ---")
            
            for item in results[:3]:
                source = item.get("source")
                title = item.get("title", "No Title")
                price = item.get("price", "Check Site")
                link = item.get("link", "#")
                
                print(f"🏬 STORE: {source}")
                print(f"📱 PRODUCT: {title[:40]}...")
                print(f"💰 PRICE: {price}")
                print("-" * 30)
                
        else:
            print(f"❌ API Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"System Crash: {e}")

# Let's test it with an iPhone
test_google_shopping("iphone 15")