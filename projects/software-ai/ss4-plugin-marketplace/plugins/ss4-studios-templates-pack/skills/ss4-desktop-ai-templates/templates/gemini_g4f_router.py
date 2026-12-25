# SS4 Studios Zero-Cost AI Fallback Router
import os

def ask_ss4_ai(prompt: str) -> str:
    # 1. Try primary free-tier Gemini API
    api_key = os.getenv("GEMINI_API_KEY", "")
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            if resp and resp.text:
                return resp.text
        except Exception as e:
            print(f"[SS4 Studios] Gemini fallback triggered: {e}")

    # 2. Automatic fallback to g4f provider
    try:
        import g4f
        return g4f.ChatCompletion.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": prompt}]
        )
    except Exception as e:
        return f"[SS4 Studios] All providers unavailable: {e}"
