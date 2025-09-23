import os
from fastapi import FastAPI
from pydantic import BaseModel
from huggingface_hub import InferenceClient

app = FastAPI()

# ✅ HuggingFace Inference API 클라이언트
#    Render 환경변수에 HF_TOKEN 등록 필요
client = InferenceClient(
    "nlptown/bert-base-multilingual-uncased-sentiment",
    token=os.environ.get("HF_TOKEN")
)

labels = ["1 star", "2 stars", "3 stars", "4 stars", "5 stars"]
emojis = ["😡", "🙁", "😐", "😊", "🤩"]

# 요청 구조
class ReviewInput(BaseModel):
    text: str
    restaurant_id: str
    source: str
    user_id: str | None = None

class KeywordInput(BaseModel):
    keyword: str

# 키워드 매핑
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

# 감성 분석 API
@app.post("/analyze")
def analyze(input: ReviewInput):
    result = client.text_classification(input.text)
    label = result[0]["label"]
    score = result[0]["score"]

    # 1~5 stars → 인덱스 변환
    idx = labels.index(label) if label in labels else 2

    return {
        "restaurant_id": input.restaurant_id,
        "label": label,
        "prob": score,
        "ui": {
            "emoji": emojis[idx],
            "percent": round(score * 100)
        }
    }

# 키워드 확장 API
@app.post("/expand_keywords")
def expand_keywords(req: KeywordInput):
    input_kw = req.keyword.strip()
    expanded = keyword_mapping.get(input_kw, [input_kw])
    return {"keywords": expanded}

# 루트/헬스체크
@app.get("/")
def root():
    return {"status": "ok", "message": "Sentiment API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}
