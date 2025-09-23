from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from starlette.middleware.cors import CORSMiddleware
import os, requests, time, logging

app = FastAPI(title="Meokkitlist Sentiment API")

# CORS 허용 (필요 시 제한 가능)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 모델 설정
HF_MODEL_ID = os.getenv("MODEL_NAME", "beomi/KcELECTRA-base-v2022")
HF_API_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL_ID}"
HF_HEADERS = {"Authorization": f"Bearer {os.getenv('HF_TOKEN','')}"}

# 요청 스키마
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

class KeywordInput(BaseModel):
    keyword: str

# 키워드 확장 사전
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

# 디버깅용 라우트 로깅
@app.on_event("startup")
def log_routes():
    routes = [f"{','.join(sorted(r.methods))} {r.path}" for r in app.routes if hasattr(r, "methods")]
    logging.info("🔎 Registered routes:\n" + "\n".join(routes))

# 헬스 체크
@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/health")
def health():
    return {"status": "OK"}

# 감성 분석
@app.post("/analyze")
def analyze(input: ReviewInput):
    payload = {"inputs": input.text}

    for attempt in range(3):
        r = requests.post(HF_API_URL, headers=HF_HEADERS, json=payload, timeout=30)

        if r.status_code == 503 and attempt < 2:
            time.sleep(2); continue
        if r.status_code == 429 and attempt < 2:
            time.sleep(5); continue
        if r.status_code != 200:
            raise HTTPException(status_code=r.status_code, detail=r.text)

        data = r.json()
        first = data[0]
        if isinstance(first, list):
            first = first[0]
        label = str(first.get("label", "UNKNOWN"))
        score = float(first.get("score", 0.0))
        emoji = "😊" if label.lower().startswith("pos") else "🙁"

        return {
            "restaurant_id": input.restaurant_id,
            "label": label,
            "prob": score,
            "ui": {"emoji": emoji, "percent": round(score * 100)}
        }

    raise HTTPException(status_code=500, detail="Failed after retries")

# 키워드 확장
@app.post("/expand_keywords")
def expand_keywords(req: KeywordInput):
    kw = req.keyword.strip()
    return {"keywords": keyword_mapping.get(kw, [kw])}
