from google import genai
from app.config import get_settings

s = get_settings()
client = genai.Client(api_key=s.gemini_api_key)
r = client.models.generate_content(model=s.llm_model, contents="Decime hola en una frase.")
print(r.text)