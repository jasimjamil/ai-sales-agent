FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8000
# One worker only: the scheduler runs inside the web process.
CMD ["sh", "-c", "uvicorn closer.api:app --host 0.0.0.0 --port ${PORT} --workers 1"]
