FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y gcc libpq-dev libgomp1 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV TF_CPP_MIN_LOG_LEVEL=3

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head 2>/dev/null || alembic stamp head && uvicorn main:app --host 0.0.0.0 --port 8000 --reload"]

