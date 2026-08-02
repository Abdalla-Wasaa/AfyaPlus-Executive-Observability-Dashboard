FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# The docker-compose service mounts the real project root over this at
# runtime (`.:/app`), so the container always sees whatever
# full_evaluation_results.csv / drift / cost artifacts you last generated
# locally — this COPY only makes the image runnable standalone
# (`docker build` + `docker run` with no compose/volumes).
COPY . .

EXPOSE 8050

CMD ["uvicorn", "dashboard.app:app", "--host", "0.0.0.0", "--port", "8050"]
