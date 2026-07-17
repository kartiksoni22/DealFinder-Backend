from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
import os, json, requests, re, difflib
import concurrent.futures
from dotenv import load_dotenv

load_dotenv()
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def normalize_query(query: str):
    query = re.sub(r'[^a-zA-Z0-9\s]', '', query)
    return re.sub(r'\s+', ' ', query.strip().lower())

def get_fuzzy_ratio(word, text):
    if word in text: return 1.0
    words = text.split()
    if not words: return 0.0
    return max(difflib.SequenceMatcher(None, word, w).ratio() for w in words)

def get_ecommerce_score(title: str, query: str):
    title_lower = title.lower()
    query_words = query.split()
    score = 100 
    if "case" not in query and "cover" not in query and "glass" not in query:
        junk_words = ["case", "cover", "glass", "protector", "skin", "guard", "strap", "cable", "adapter", "charger"]
        if any(junk in title_lower for junk in junk_words):
            return -10000 
    if query in title_lower: score += 10000
    for word in query_words:
        if word in title_lower: score += 1000 
        elif get_fuzzy_ratio(word, title_lower) > 0.8: score += 800  
    if "iphone" in query or "apple" in query:
        if "iphone" in title_lower or "apple" in title_lower or "mac" in title_lower: score += 2000
    if "samsung" in query or "galaxy" in query:
        if "samsung" in title_lower or "galaxy" in title_lower: score += 2000
    modifiers = ["pro", "max", "ultra", "plus", "mini", "fe"]
    for mod in modifiers:
        if mod in query_words and mod in title_lower: score += 500 
    return score

def fetch_amazon(norm_query):
    try:
        url = "https://real-time-amazon-data.p.rapidapi.com/search"
        headers = {"X-RapidAPI-Key": os.getenv("RAPID_API_KEY"), "X-RapidAPI-Host": "real-time-amazon-data.p.rapidapi.com"}
        params = {"query": norm_query, "country": "IN", "sort_by": "RELEVANCE"}
        resp = requests.get(url, headers=headers, params=params).json()
        products = resp.get("data", {}).get("products", [])
        return [{"platform": "AMAZON", "product_name": p.get("product_title", ""), "price": p.get("product_price", "N/A"), "image": p.get("product_photo", ""), "link": p.get("product_url", ""), "rating": p.get("product_star_rating", "N/A"), "reviews": p.get("product_num_ratings", 0), "snippet": p.get("product_title", "") } for p in products]
    except: return []

def fetch_flipkart(norm_query):
    try:
        params = {"engine": "google_shopping", "q": norm_query, "gl": "in", "hl": "en", "api_key": os.getenv("SERPAPI_KEY")}
        resp = requests.get("https://serpapi.com/search", params=params).json()
        results = resp.get("shopping_results", [])
        return [{"platform": f"{item.get('source', 'STORE').upper()}", "product_name": item.get("title", ""), "price": item.get("price", "N/A"), "image": item.get("thumbnail", ""), "link": item.get("link", ""), "rating": item.get("rating", "N/A"), "reviews": item.get("reviews", 0), "snippet": item.get("snippet", item.get("title", ""))} for item in results]
    except: return []

def fetch_all_data(query):
    norm_query = normalize_query(query)
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_amazon = executor.submit(fetch_amazon, norm_query)
        future_flipkart = executor.submit(fetch_flipkart, norm_query)
        amazon_data = future_amazon.result()
        flipkart_data = future_flipkart.result()
    combined_data = amazon_data + flipkart_data
    scored_data = []
    for item in combined_data:
        score = get_ecommerce_score(item["product_name"], norm_query)
        if score > 0:
            item["score"] = score
            scored_data.append(item)
    scored_data.sort(key=lambda x: x["score"], reverse=True)
    for item in scored_data: item.pop("score", None)
    return scored_data[:12]

@app.get("/search")
def get_deals(query: str):
    data = fetch_all_data(query)
    if not data: return {"error": "No products found across major stores. Please try modifying your search."}
    return {"data": data}

@app.get("/ai-analyze")
def analyze_deal(name: str, price: str, platform: str = "Retail", snippet: str = ""):
    try:
        prompt = f"""You are an exact Data Parsing Engine. RAW DATA: Product: {name}, Price: {price}, Platform: {platform}, Snippet: {snippet}.
        RULES: strictly ground features from raw data. Generate highly realistic standard offers based on platform. Generate realistic EMI & Delivery.
        OUTPUT PURE JSON ONLY: {{"official_description": "3-sentence review from facts.", "feature_analysis": [{{"feature": "f1", "benefit": "b1"}}], "offers_and_delivery": {{"bank_offers": ["o1"], "emi_options": "emi text", "delivery": "del text"}}, "verdict": "verdict", "pros": ["p1"], "cons": ["c1"]}}"""
        payload = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}
        headers = {"Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}", "Content-Type": "application/json"}
        resp = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers).json()
        return {"status": "success", "data": json.loads(resp["choices"][0]["message"]["content"])}
    except Exception as e: return {"error": str(e)}

@app.get("/chat")
def chatbot_reply(message: str):
    try:
        prompt = f"""
        You are Kartik, a smart, highly empathetic, and friendly E-commerce shopping assistant.
        User says: "{message}"
        
        Rules:
        1. EMPATHY & SENTIMENT FIRST: Analyze the user's emotion (e.g., frustrated, confused, in a hurry, excited). Start your response by validating their feeling naturally like a human friend (e.g., "Don't stress, I've got you!", "Oh, that's exciting!", "I know finding the right one is confusing...").
        2. If they ask for recommendations (e.g., 'best laptops under 50k'), list top 3-4 specific popular products with estimated prices.
        3. Keep your response conversational, brief, and directly helpful.
        4. ALWAYS end your response with an instruction like: "You can copy and search for any of these models in the top search bar to check live deals and offers!"
        5. Do not use markdown like ** bold **, keep it plain text but well spaced.
        """
        payload = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "system", "content": prompt}]}
        headers = {"Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}", "Content-Type": "application/json"}
        resp = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers).json()
        reply = resp["choices"][0]["message"]["content"]
        return {"reply": reply}
    except Exception as e:
        return {"reply": "Oops! I am facing a network issue right now. You can directly use the search bar above to find your product!"}

# 🚀 THE BULLETPROOF IMAGE PROXY ENGINE (Bypasses Amazon/Flipkart Firewalls)
@app.get("/image")
def proxy_image(url: str):
    try:
        # Spoofing as a real Google Chrome Browser on Windows
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        return Response(content=resp.content, media_type=resp.headers.get("Content-Type", "image/jpeg"))
    except Exception as e:
        return Response(status_code=404)