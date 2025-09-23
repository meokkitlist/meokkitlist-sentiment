from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch
import os

app = FastAPI()

# Lazy-loaded sentiment pipeline and tokenizer
tokenizer = None
model = None
sentiment_pipeline = None

def load_model():
    """
    Load the sentiment model only once when first needed.
    Use a model name from the MODEL_NAME env variable or fall back to a default.
    Apply low_cpu_mem_usage and dynamic quantization to save memory.
    """
    global tokenizer, model, sentiment_pipeline
    if sentiment_pipeline is None:
        model_name = os.environ.get("MODEL_NAME", "WhitePeak/bert-base-cased-Korean-sentiment")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSequenceClassification.from_pretrained(
            model_name,
            low_cpu_mem_usage=True,
            torch_dtype=torch.float16  # reduces memory footprint
        )
        # Apply dynamic quantization to compress Linear layers to INT8 if possible
        try:
            model = torch.quantization.quantize_dynamic(
                model, {torch.nn.Linear}, dtype=torch.qint8
            )
        except Exception:
            # Quantization can fail for some models; ignore and continue
            pass
        sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model=model,
            tokenizer=tokenizer,
            device=-1  # CPU inference
        )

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

# Example keyword mapping (if used)
keyword_mapping = {
    "날씨는 맑음": ["날씨", "맑음", "더움", "시원함"],
    "매콤한 맛": ["매운맛", "고추", "얼큰", "불맛"],
    "눈 오는 날": ["눈", "추움", "국물", "따뜻함"],
    "바다 보면서 먹기 좋은": ["바다", "뷰맛집", "해산물", "광안리"],
}

# Sentiment API
@app.post("/analyze")
def analyze(input: ReviewInput):
    load_model()
    # Run the pipeline on the input text
    result = sentiment_pipeline(input.text)[0]
    label = result["label"]
    score = float(result["score"])
    # Map labels to a simple positive/negative with emojis
    # The underlying model returns 'positive' or 'negative' labels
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
