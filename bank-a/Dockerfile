FROM public.ecr.aws/docker/library/python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER nobody
EXPOSE 9001
CMD ["gunicorn", "--bind", "0.0.0.0:9001", "--worker-tmp-dir", "/dev/shm", "app:app"]
