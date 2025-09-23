# 베이스 이미지: 가볍고 보안 업데이트 포함된 slim 버전
FROM python:3.10-slim

# 컨테이너 내부 작업 디렉토리
WORKDIR /app

# 필수 패키지 설치: pip 최신화 + requirements 설치
COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# 애플리케이션 코드 복사
COPY main.py .

# Render는 EXPOSE 무시하지만 로컬 실행 시 유용
EXPOSE 10000

# ✅ Render는 자동으로 $PORT 환경변수를 주입하므로 그대로 사용
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$PORT"]
