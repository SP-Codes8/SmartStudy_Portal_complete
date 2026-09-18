import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

print(f"Library Version: {genai.__version__}")

if not GEMINI_API_KEY:
    print("Error: GEMINI_API_KEY not found in environment.")
else:
    genai.configure(api_key=GEMINI_API_KEY)
    print("Listing available models...")
    try:
        for m in genai.list_models():
            print(f"Model ID: {m.name} | Methods: {m.supported_generation_methods}")
    except Exception as e:
        print(f"Error listing models: {e}")
