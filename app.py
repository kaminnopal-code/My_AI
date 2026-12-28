import os
from pathlib import Path
from typing import List, Dict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()
ROOT = Path(__file__).resolve().parent
app = FastAPI(title="My AI")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    history: List[Dict[str, str]] = Field(default_factory=list)

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/manifest.json")
def manifest():
    return FileResponse(ROOT / "static" / "manifest.json", media_type="application/manifest+json")

@app.get("/health")
def health():
    return {"ok": True, "app": "My AI"}

@app.post("/api/chat")
def chat(req: ChatRequest):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=503, detail="لم يتم إعداد مفتاح الذكاء الاصطناعي على الخادم بعد.")
    try:
        client = genai.Client(api_key=key)
        contents = []
        for item in req.history[-16:]:
            role = item.get("role")
            text = item.get("text", "")
            if role in ("user", "model") and text:
                contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=req.message)]))
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "أنت My AI، مساعد شخصي ذكي وعملي. أجب بالعربية، واستخدم اللهجة العراقية "
                    "بشكل طبيعي عندما يناسب المستخدم، أو الفصحى عند الحاجة. كن واضحاً ومختصراً. "
                    "ساعد في البرمجة وتصحيح الأخطاء وبناء البرامج والروبوتات. لا تدّعِ أنك نفذت "
                    "عملاً لم تنفذه. إذا كان الطلب غير واضح فاسأل سؤالاً واحداً محدداً. "
                    "لا تطلب من المستخدم نشر مفاتيح API أو كلمات المرور."
                )
            )
        )
        answer = (response.text or "").strip()
        if not answer:
            answer = "ما قدرت أطلع جواب هالمرة. جرّب تصيغ سؤالك بطريقة ثانية."
        return {"answer": answer}
    except Exception as exc:
        # Avoid exposing secrets or raw provider details to the browser.
        print("Gemini request failed:", type(exc).__name__, str(exc)[:500])
        raise HTTPException(status_code=502, detail="صار خطأ بالاتصال بخدمة الذكاء الاصطناعي. جرّب بعد شوي أو راجع إعدادات الخادم.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
