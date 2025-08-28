FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir fastapi==0.112.0 uvicorn[standard]==0.30.6 pydantic==2.8.2 boto3==1.34.162 qdrant-client==1.9.2 opensearch-py==2.6.0 requests-aws4auth==1.2.3
COPY . .
EXPOSE 8083
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8083"]
