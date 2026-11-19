FROM python:3.12-slim
RUN pip install --no-cache-dir pytest==8.3.5
WORKDIR /app
COPY seed.db /app/seed.db
COPY query.sql /app/query.sql
