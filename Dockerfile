FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY main.py .

EXPOSE 10000

# Render가 $PORT 환경변수를 자동 주입함 (root-path 제거!)
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
