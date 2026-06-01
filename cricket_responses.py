import os
import time
import requests
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Get GROQ API credentials
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "groq-1")
GROQ_API_URL = os.getenv("GROQ_API_URL")

# Check credentials
GROQ_AVAILABLE = bool(GROQ_API_KEY)

# Define fallback cricket answers for basic queries if the API is offline
FALLBACK_ANSWERS = {
    "rule": "Cricket is played between two teams of 11 players. The batting team tries to score runs by hitting a ball bowled to them, while the fielding team tries to dismiss the batters and restrict runs. Main modes of dismissal include bowled, caught, LBW, run out, and stumped.",
    "lbw": "LBW stands for Leg Before Wicket. A batsman can be given out LBW if the ball strikes their body (usually the pad) in line with the stumps, would have gone on to hit the wickets, and was not hit by the bat first.",
    "world cup": "The ICC Cricket World Cup is the premier international championship of one-day cricket. The most successful team is Australia (6 titles). India has won it twice (1983 and 2011).",
    "ipl": "The Indian Premier League (IPL) is a professional Men's T20 cricket league in India, contested by ten teams. Founded in 2007, it is one of the most-watched sporting leagues in the world.",
    "format": "Cricket is played in three main formats: Test Matches (5 days, unlimited overs), One Day Internationals (ODIs - 50 overs per side), and Twenty20 (T20 - 20 overs per side).",
    "century": "A century is a score of 100 or more runs by a single batsman in a single innings. Sachin Tendulkar holds the record for the most international centuries (100).",
}

def call_groq(prompt_text, timeout=20):
    """Call the GROQ inference endpoint using the requests library.
    Tries the official api.groq.com chat completion endpoint first, then falls back to legacy/custom formats.
    """
    if not GROQ_AVAILABLE:
        return None

    # 1. Try the official Groq API endpoint first since we have a valid key
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {
                "role": "user",
                "content": prompt_text
            }
        ],
        "temperature": 0.7
    }
    
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        resp.raise_for_status()
        j = resp.json()
        if isinstance(j, dict) and "choices" in j and len(j["choices"]) > 0:
            return j["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print("Groq standard chat API failed, trying legacy custom URL:", e)

    # 2. Fall back to the legacy/custom URL structure from .env if the official one failed
    legacy_url = GROQ_API_URL or f"https://api.groq.ai/v1/models/{GROQ_MODEL}/infer"
    legacy_headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    legacy_payload = {"input": prompt_text}

    try:
        resp = requests.post(legacy_url, headers=legacy_headers, json=legacy_payload, timeout=timeout)
        resp.raise_for_status()
        j = resp.json()
    except Exception as e:
        print("Groq custom request failed:", e)
        return None

    # Try several common JSON response formats
    if isinstance(j, dict):
        for key in ("outputs", "result", "text", "response"):
            if key in j:
                val = j[key]
                if isinstance(val, str):
                    return val.strip()
                if isinstance(val, list) and val:
                    first = val[0]
                    if isinstance(first, dict):
                        for sub in ("content", "text", "output"):
                            if sub in first and isinstance(first[sub], str):
                                return first[sub].strip()
                    elif isinstance(first, str):
                        return first.strip()

    return resp.text.strip()

def get_static_fallback(user_msg):
    """Returns a simple static answer if the message matches basic keywords."""
    text = user_msg.lower()
    for key, answer in FALLBACK_ANSWERS.items():
        if key in text:
            return answer
    return (
        "I am a Cricket Chatbot. I can answer questions about cricket rules, players, "
        "history, tournaments (like the World Cup or IPL), and stats. Please ask a specific cricket question!"
    )

def fetch_realtime_news(query):
    """Fetch real-time news headlines from Google News RSS feed to inject as context."""
    import urllib.parse
    import warnings
    from bs4 import BeautifulSoup
    from bs4 import XMLParsedAsHTMLWarning
    
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    
    encoded_query = urllib.parse.quote(query)
    # Target Indian/Global news for cricket queries
    url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
    
    try:
        r = requests.get(url, timeout=6)
        if r.status_code != 200:
            return ""
        
        soup = BeautifulSoup(r.text, 'html.parser')
        items = soup.find_all('item')
        
        context_lines = []
        for item in items[:15]:
            title = item.title.text if item.title else ""
            pub_date = item.pubdate.text if item.pubdate else ""
            if title:
                context_lines.append(f"- {title} (Published: {pub_date})")
                
        return "\n".join(context_lines)
    except Exception as e:
        print("Failed to fetch real-time news:", e)
        return ""

def get_cricket_response(user_msg):
    """Generate a response using Groq with real-time news context, falling back to static answers if offline."""
    user_msg = (user_msg or "").strip()
    if not user_msg:
        return "Please type a question about cricket."

    if not GROQ_AVAILABLE:
        return get_static_fallback(user_msg)

    # Fetch real-time news context
    context = fetch_realtime_news(user_msg)

    prompt = f"""
You are a Cricket Expert Chatbot named CreaseAI. You have deep knowledge of cricket rules, history, players, matches, statistics, tournaments (like the IPL, ICC World Cup, Ashes), and strategies.

Current Year: 2026
"""

    if context:
        prompt += f"""
Real-time News/Search Context:
{context}

Use the above real-time context to answer questions about recent matches, tournaments (like the 2025 or 2026 seasons), or recent news.
"""

    prompt += f"""
User Question:
{user_msg}

Guidelines:
- Answer the user's question about cricket in an enthusiastic, informative, and clear manner.
- If the real-time context is relevant, prioritize that information.
- If the question is NOT related to cricket in any way, gently remind the user that you are a cricket expert, but do your best to relate it to cricket if possible.
- Keep your formatting clean (using simple markdown or paragraphs).
"""

    try:
        response = call_groq(prompt)
        if response:
            return response
    except Exception as e:
        print("Model inference failed:", e)

    return get_static_fallback(user_msg)
