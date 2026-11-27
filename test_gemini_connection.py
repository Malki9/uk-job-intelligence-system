import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)

response = client.models.generate_content(
    model=MODEL,
    contents='Reply with exactly: {"status":"ok"}'
)

print("Gemini connection successful!")
print("Model:", MODEL)
print("Response:", response.text)