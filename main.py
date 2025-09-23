from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import requests

app = FastAPI()

# Hugging Face 모델 정보
HF_MODEL_ID = os.environ.get("MODEL_NAME", "beomi/KcELECTRA-base-v2022")
HF_API_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL_ID}"
HF_HEADERS = {"Authorization": f"Bearer {os.getenv('HF_TOKEN')}"}

# Health check endpoint for Render
@app.get("/health")
def health():
    return {"status": "OK"}

# Request schemas
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

class KeywordInput(BaseModel):
    keyword: str

# Example keyword mapping (can be extended)
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

# Sentiment API (calls Hugging Face Inference API)
@app.post("/analyze")
def analyze(input: ReviewInput):
    payload = {"inputs": input.text}
    response = requests.post(HF_API_URL, headers=HF_HEADERS, json=payload)

    if response.status_code == 503:
        # Model is loading (lazy loading issue on Hugging Face side)
        raise HTTPException(status_code=503, detail="Model is loading, please retry shortly")
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    # Hugging Face API 응답은 일반적으로 [{"label": "...", "score": ...}, ...] 형식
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

# Keyword expansion API (unchanged)
@app.post("/expand_keywords")
def expand_keywords(req: KeywordInput):
    input_kw = req.keyword.strip()
    expanded = keyword_mapping.get(input_kw, [input_kw])
    return {"keywords": expanded}
