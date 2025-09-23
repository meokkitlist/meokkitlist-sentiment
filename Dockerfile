# Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# 전체 앱 코드 복사 (main.py만 말고, 나중에 파일 분리 대비)
COPY . .

EXPOSE 10000

# ✅ 쉘 모드 X → 리스트 형식 CMD 권장
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "10000"]
