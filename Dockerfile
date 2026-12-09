FROM python:3.11-slim
WORKDIR /celltrack
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY celltrack ./celltrack
COPY sample_data ./sample_data
COPY tests ./tests
CMD ["python", "-B", "-m", "celltrack"]
