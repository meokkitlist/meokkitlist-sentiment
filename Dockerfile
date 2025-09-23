FROM python:3.10-slim

WORKDIR /app

# 필수 패키지 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 코드 복사
COPY main.py .

# Render는 EXPOSE 무시하지만 로컬 실행 편의를 위해 추가
EXPOSE 10000

# ✅ Render는 $PORT 환경변수 사용
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
