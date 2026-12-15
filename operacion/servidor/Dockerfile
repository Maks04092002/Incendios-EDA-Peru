FROM python:3.12.16-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv/incendios
COPY requirements-lock.txt ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-lock.txt

COPY app/ ./app/
USER 10001:10001
EXPOSE 8000
