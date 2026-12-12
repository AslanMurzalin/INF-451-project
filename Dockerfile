# Build the React application first so the API container can serve the complete app.
FROM node:22-alpine AS frontend-builder
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini main.py ./
COPY seed.py ./
COPY --from=frontend-builder /frontend/dist ./frontend/dist

EXPOSE 10000
CMD ["sh", "-c", "alembic upgrade head && python -c 'import main' && python seed.py && uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000}"]
