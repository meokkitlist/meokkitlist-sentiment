FROM python:3.10-slim

# 필수 패키지 설치 (git은 transformers 모델 다운로드 시 필요)
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 파이썬 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip --root-user-action=ignore
RUN pip install --no-cache-dir --force-reinstall "numpy==1.26.4" --root-user-action=ignore
RUN pip install --no-cache-dir -r requirements.txt --root-user-action=ignore

# 코드 복사 (모델 다운로드는 실행 시점에 처리 → 빌드 단계에서 메모리 절약)
COPY main.py .
COPY download_model.py .

# Render는 EXPOSE 무시하지만 로컬 실행 편의를 위해 남겨둠
EXPOSE 10000

# ✅ Render는 $PORT 환경변수를 사용하므로 문자열 CMD로 실행해야 포트 치환 가능
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
