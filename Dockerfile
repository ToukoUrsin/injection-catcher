FROM python:3.12-alpine
WORKDIR /app
COPY arena ./arena
COPY app ./app
COPY data ./data
COPY numbers.json ./
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
RUN python -c "import sys; sys.path.insert(0,'.'); import arena.catcher"
EXPOSE 8080
CMD ["python", "app/server.py"]
