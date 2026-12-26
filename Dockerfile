FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY config.py .
RUN python -c "from config import MODEL; from sentence_transformers import SentenceTransformer; SentenceTransformer(MODEL, device='cpu')"
COPY . .
CMD ["python", "app.py"]
