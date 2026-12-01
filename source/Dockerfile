FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.128.2 uvicorn==0.48.0
COPY app.py .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
