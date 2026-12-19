FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app
COPY requirements-cloud.txt ./
RUN pip install --no-cache-dir -r requirements-cloud.txt
COPY . .

EXPOSE 8080
CMD ["sh", "-c", "streamlit run app/command_center.py --server.address=0.0.0.0 --server.port=${PORT:-8080} --server.headless=true"]
