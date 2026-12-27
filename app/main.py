import os, re, logging
import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("noc")

APP_TOKEN = os.environ["APP_TOKEN"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-lite")
MT_URL = os.environ.get("MT_URL", "").strip().rstrip("/")
if MT_URL and not MT_URL.startswith(("http://", "https://")):
    MT_URL = "https://" + MT_URL
MT_USER = os.environ.get("MT_USER", "")
MT_PASS = os.environ.get("MT_PASS", "")

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=45000),
)
app = FastAPI()


@app.exception_handler(Exception)
async def on_error(request: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse({"detail": "Error internal: " + type(exc).__name__}, status_code=500)


SYSTEM = (
    "Kamu NOC senior ISP. Analisis log Mikrotik/ONU/OLT dalam bahasa Indonesia dengan format: "
    "1) Ringkasan, 2) Penyebab paling mungkin (urut), 3) Langkah cek berurutan. "
    "Jika data kurang, sebutkan data apa yang perlu dikirim. Jangan mengarang fakta."
)

RULES = [
    (re.compile(r"(?i)(password|passwd|pass|secret|key)\s*[=:]\s*\S+"), r"\1=***"),
    (re.compile(r"\b(\d{1,3}\.\d{1,3}\.\d{1,3})\.\d{1,3}\b"), r"\1.x"),
]


def redact(t: str) -> str:
    for rx, rep in RULES:
        t = rx.sub(rep, t)
    return t


def auth(token: str):
    if token != APP_TOKEN:
        raise HTTPException(401, "Token salah")


def ask(prompt: str) -> str:
    try:
        out = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=SYSTEM, max_output_tokens=1500),
        )
        return out.text or "(Gemini mengembalikan jawaban kosong)"
    except Exception as e:
        log.exception("Gemini error")
        msg = str(e)
        if "429" in msg:
            raise HTTPException(429, "Kuota Gemini habis, coba lagi nanti")
        if "API key" in msg or "API_KEY" in msg or "403" in msg or "400" in msg:
            raise HTTPException(502, "API key Gemini ditolak atau nama model salah (cek GEMINI_API_KEY dan GEMINI_MODEL)")
        raise HTTPException(502, "Gagal memanggil Gemini: " + type(e).__name__)


class Req(BaseModel):
    log: str
    keluhan: str = ""


@app.post("/api/analisis")
def analisis(r: Req, x_token: str = Header("")):
    auth(x_token)
    p = f"Keluhan: {r.keluhan}\n\nLog:\n{redact(r.log)[:20000]}"
    return {"hasil": ask(p)}


@app.post("/api/mikrotik/status")
def status(x_token: str = Header("")):
    auth(x_token)
    if not MT_URL:
        raise HTTPException(400, "MT_URL belum diset di .env")
    try:
        with httpx.Client(verify=False, timeout=10, auth=(MT_USER, MT_PASS)) as c:
            resp = c.get(f"{MT_URL}/rest/system/resource")
    except httpx.HTTPError as e:
        log.exception("Mikrotik error")
        raise HTTPException(502, "Gagal konek ke router: " + type(e).__name__)
    if resp.status_code != 200:
        raise HTTPException(502, f"Router membalas HTTP {resp.status_code} (cek user, policy rest-api, service www-ssl)")
    res = resp.json()
    return {"data": res, "hasil": ask("Rangkum kondisi router ini:\n" + redact(str(res)))}


app.mount("/", StaticFiles(directory="static", html=True), name="static")
