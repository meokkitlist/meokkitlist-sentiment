from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch

app = FastAPI()

# ✅ Lazy loading (최초 요청 시 모델 로드)
tokenizer = None
model = None
sentiment_pipeline = None

def load_model():
    global tokenizer, model, sentiment_pipeline
    if sentiment_pipeline is None:
        MODEL_NAME = "distilbert-base-multilingual-cased"
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_NAME,
            low_cpu_mem_usage=True,
            torch_dtype=torch.float16  # 메모리 절약
        )
        # ✅ 동적 양자화 (INT8 변환으로 추가 최적화)
        model = torch.quantization.quantize_dynamic(
            model, {torch.nn.Linear}, dtype=torch.qint8
        )
        sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model=model,
            tokenizer=tokenizer,
            device=-1  # CPU
        )

labels = ["POSITIVE", "NEGATIVE"]
emojis = ["😊", "🙁"]

# ✅ 요청 스키마
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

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
    load_model()
    with torch.no_grad():
        result = sentiment_pipeline(input.text)[0]

    label = result["label"]
    score = result["score"]
    idx = 0 if label.upper().startswith("POS") else 1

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

# ✅ 헬스체크 엔드포인트
@app.get("/")
def root():
    return {"status": "ok", "message": "Sentiment API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}
