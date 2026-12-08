FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_DEBUG=0

# Use the library's local time (Toronto). The slim image has no tzdata, so a
# POSIX rule is used: EST/EDT with daylight saving from March to November.
ENV TZ=EST5EDT,M3.2.0,M11.1.0

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY run.py notification_service.py ./

EXPOSE 5000

CMD ["python", "-m", "flask", "--app", "run:app", "run", "--host=0.0.0.0", "--port=5000"]
