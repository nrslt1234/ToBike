FROM python:3.12-slim

# Установка PostgreSQL Client 16
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl ca-certificates gpg && \
    mkdir -p /usr/share/postgresql-common/pgdg && \
    curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc \
        -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc && \
    gpg --batch --show-keys --with-colons \
        /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc \
        | grep -q B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8 && \
    . /etc/os-release && \
    printf 'deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt %s-pgdg main\n' "$VERSION_CODENAME" \
        > /etc/apt/sources.list.d/pgdg.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends postgresql-client-16 && \
    rm -rf /var/lib/apt/lists/*

# Установка age 1.4.0
RUN curl -fsSL --retry 3 \
        https://github.com/FiloSottile/age/releases/download/v1.4.0/age-v1.4.0-linux-amd64.tar.gz \
        -o /tmp/age.tar.gz && \
    echo "63d2f666efd5456eff86c956449ecb322f2b6eb6c5a5af4714ebb318650867cd  /tmp/age.tar.gz" \
        | sha256sum -c - && \
    mkdir /tmp/age-extract && \
    tar -xzf /tmp/age.tar.gz -C /tmp/age-extract --strip-components=1 && \
    install -m 755 /tmp/age-extract/age /usr/local/bin/age && \
    rm -rf /tmp/age.tar.gz /tmp/age-extract

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY DataBase ./DataBase
COPY static ./static
COPY templates ./templates
COPY schemas.py .
COPY security.py .
copy migrations ./migrations
copy alembic.ini .
COPY backup.py .

EXPOSE 8000

CMD ["sh", "-c", "python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]