

FROM python:3.14-slim

ENV HOST=0.0.0.0
ENV PORT=5000

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN mkdir -p /dados

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install gunicorn==27.0.1
COPY . .

EXPOSE ${PORT}

CMD ["python", "main.py"]
#CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "main:app"]
#CMD gunicorn --bind "${HOST}:${PORT}" --workers 1 --threads 4 main:app