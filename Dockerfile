FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Entraîne le modèle pendant la construction : run.sh vérifie le md5 des données et
# refuse l'image si le modèle ne passe pas la porte de qualité
RUN ./run.sh

# Le service ne tourne pas en root (bonus)
RUN useradd --create-home --uid 1000 velocite && chown -R velocite /app
USER velocite

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
