from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import os
import requests
import time
from fastapi.openapi.utils import get_openapi

# Root Path 처리
root_path = os.getenv("FASTAPI_ROOT_PATH", "")
app = FastAPI(root_path=root_path)

# Swagger UI 경로 오류 방지
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Meokkitlist Sentiment API",
        version="1.0.0",
        description="감성 분석 및 키워드 확장 API",
        routes=app.routes,
    )
    openapi_schema["servers"] = [{"url": root_path or "/"}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Hugging Face 모델 정보
HF_MODEL_ID = os.environ.get("MODEL_NAME", "beomi/KcELECTRA-base-v2022")
HF_API_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL_ID}"
HF_HEADERS = {"Authorization": f"Bearer {os.getenv('HF_TOKEN')}"}

# Request schemas
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

class KeywordInput(BaseModel):
    keyword: str

# 예시 키워드 매핑
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

@app.get("/health")
def health():
    return {"status": "OK"}

@app.get("/")
def root():
    return {"status": "ok", "message": "Sentiment API running"}

@app.post("/analyze")
def analyze(input: ReviewInput):
    payload = {"inputs": input.text}

    for attempt in range(3):
        response = requests.post(
            HF_API_URL, headers=HF_HEADERS, json=payload, timeout=30
        )

        if response.status_code == 503:
            if attempt < 2:
                time.sleep(2)
                continue
            raise HTTPException(status_code=503, detail="Model is loading, retry later")

        if response.status_code == 429:
            if attempt < 2:
                time.sleep(5)
                continue
            raise HTTPException(status_code=429, detail="Too many requests, slow down")

        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=response.text)

        result = response.json()[0]
        label = result["label"]
        score = float(result["score"])

        idx = 0 if label.lower().startswith("pos") else 1
        emojis = ["😊", "🙁"]

        return {
            "restaurant_id": input.restaurant_id,
            "label": label,
            "prob": score,
            "ui": {
                "emoji": emojis[idx],
                "percent": round(score * 100)
            }
        }

    raise HTTPException(status_code=500, detail="Failed after retries")

@app.post("/expand_keywords")
def expand_keywords(req: KeywordInput):
    input_kw = req.keyword.strip()
    expanded = keyword_mapping.get(input_kw, [input_kw])
    return {"keywords": expanded}
