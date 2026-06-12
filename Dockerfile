FROM python:3.12-slim

# ─────────────────────────────
# dépendances système minimales
# ─────────────────────────────
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ─────────────────────────────
# utilisateur non-root
# ─────────────────────────────
RUN useradd -m -u 1000 appuser

WORKDIR /app

# ─────────────────────────────
# dépendances Python
# ─────────────────────────────
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ─────────────────────────────
# code app
# ─────────────────────────────
COPY . .

# ─────────────────────────────
# permissions propres
# ─────────────────────────────
RUN chown -R appuser:appuser /app

# dossier writable obligatoire (IMPORTANT avec read_only)
RUN mkdir -p /tmp /var/tmp && \
    chown -R appuser:appuser /tmp /var/tmp

# ─────────────────────────────
# sécurité runtime
# ─────────────────────────────
USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# ─────────────────────────────
# port
# ─────────────────────────────
EXPOSE 5000

# ─────────────────────────────
# gunicorn hardened
# ─────────────────────────────
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "2", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--preload", \
     "app:app"]
