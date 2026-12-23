FROM node:22-bookworm-slim AS dashboard
WORKDIR /web
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/index.html ./
COPY frontend/src ./src
RUN npm run build

FROM python:3.12-slim-bookworm AS service
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_URL=/tmp/review.sqlite
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/fixtures ./fixtures
COPY backend/migrations ./migrations
COPY --from=dashboard /web/dist /srv/frontend/dist
USER 10001:10001
EXPOSE 8080
CMD ["python","-m","uvicorn","app.api:app","--host","127.0.0.1","--port","8080"]
