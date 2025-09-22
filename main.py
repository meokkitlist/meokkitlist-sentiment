from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch

app = FastAPI()

# ✅ 모델 및 토크나이저 로드 (경량 distilbert)
MODEL_PATH = "./model/distilbert_model"
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)

# ✅ HuggingFace 파이프라인 구성
sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model=model,
    tokenizer=tokenizer,
    device=-1  # CPU 강제
)

labels = ["POSITIVE", "NEGATIVE"]  # DistilBERT는 기본적으로 이 구조
emojis = ["😊", "🙁"]

# ✅ 감성 분석 요청 구조
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

# ✅ 키워드 확장 요청 구조
class KeywordInput(BaseModel):
    keyword: str

# ✅ 임시 키워드 매핑
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

# ✅ 감성 분석 API
@app.post("/analyze")
def analyze(input: ReviewInput):
    with torch.no_grad():
        result = sentiment_pipeline(input.text)[0]

    label = result["label"]
    score = result["score"]

    if label.upper().startswith("POS"):
        idx = 0
    else:
        idx = 1

    return {
        "restaurant_id": input.restaurant_id,
        "label": label,
        "prob": score,
        "ui": {
            "emoji": emojis[idx],
            "percent": round(score * 100)
        }
    }

# ✅ 키워드 확장 API
@app.post("/expand_keywords")
def expand_keywords(req: KeywordInput):
    input_kw = req.keyword.strip()
    expanded = keyword_mapping.get(input_kw, [input_kw])
    return {"keywords": expanded}
