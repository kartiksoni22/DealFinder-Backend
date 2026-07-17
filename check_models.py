import os
import requests
from dotenv import load_dotenv

# .env file load kar rahe hain
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("❌ Error: GEMINI_API_KEY nahi mili .env file mein!")
else:
    print("🔍 Fetching available models for your API Key...\n")
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
    
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        print("✅ SUCCESS! Here are the models you can use for generateContent:\n")
        
        for model in data.get('models', []):
            # Hum sirf wo models chahte hain jo text generate kar sakein
            if 'generateContent' in model.get('supportedGenerationMethods', []):
                print(f"👉 {model['name']}")
                
        print("\n📝 INSTRUCTION:")
        print("Upar list mein se jo pehla naam aaye (e.g., models/gemini-xxx), usko URL mein copy kar dena!")
    else:
        print(f"❌ Failed to fetch models. Status: {response.status_code}")
        print(response.text)