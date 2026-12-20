FROM python:3.11-slim

RUN pip install --no-cache-dir pytest==8.3.5 six pre-commit lxml

RUN pip install --no-cache-dir packtools

ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /evaluation

USER 65534:65534
