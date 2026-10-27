import os
from groq import Groq

print("Key Loaded:", os.getenv("GROQ_API_KEY"))

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

try:
    r = client.chat.completions.create(
        model="llama3-8b-8192",
        messages=[{"role":"user","content":"hi"}]
    )
    print("Groq API Working!")
except Exception as e:
    print("Groq API Error:", e)
