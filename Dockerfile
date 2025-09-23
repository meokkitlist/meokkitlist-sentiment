# Dockerfile (수정본)
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY main.py .

EXPOSE 10000

# ✅ root-path 제거하고 단순하게 실행
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "10000"]
