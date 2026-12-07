# Dockerfile — M1-B2 Pyrenex Risk API

# 1. Base image (fournie — python:3.11-slim, légère et suffisante ici)
FROM python:3.11-slim

# 2. User non-root 
RUN useradd --create-home --shell /bin/bash --uid 1000 appuser

# 3. Working directory
WORKDIR /home/appuser/app

# 4. Dépendances en premier (cache layer)
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 5. Code applicatif
COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser models/ ./models/

# 5bis. Dossier de logs : l'application écrit dans logs/ (app/main.py).
#    `logs/` est exclu de l'image par .dockerignore et WORKDIR crée un dossier
#    qui appartient à root : sans cette étape le service plante au démarrage
#    (PermissionError). Crée le dossier et donne-en la propriété à appuser :
#    RUN mkdir -p logs && chown -R appuser:appuser logs
#    (cette ligne vient AVANT le passage à USER appuser)
RUN mkdir -p logs && chown -R appuser:appuser logs

# 6. Passer au user appuser
USER appuser

# 7. Port exposé (documentaire)
EXPOSE 8000

# 8. Healthcheck (cf. mini-cours 02) : --interval=10s --timeout=5s
#    --start-period=15s --retries=3
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1


# 9. CMD uvicorn (en forme exec, --host 0.0.0.0, port 8000)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
