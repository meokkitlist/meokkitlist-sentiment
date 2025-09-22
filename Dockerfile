FROM python:3.10-slim

# 필수 패키지 설치 (git은 transformers 모델 다운로드 시 필요)
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 파이썬 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 모델 다운로드 스크립트 복사 & 실행
COPY download_model.py .
RUN python download_model.py

# FastAPI 코드 복사
COPY main.py .

# 포트 (Render 기본 권장 포트는 10000)
EXPOSE 10000

# FastAPI 실행
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "10000"]
