FROM python:3.12-slim

WORKDIR /app

RUN useradd --no-create-home --uid 1000 loader

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY load_attack.py .

USER loader

ENTRYPOINT ["python", "load_attack.py"]
