# syntax=docker/dockerfile-upstream:master-labs

FROM python:3.14-slim-trixie

ENV DJANGO_SETTINGS_MODULE=config.settings

COPY . /app

RUN <<EOT
    apt update
    apt install -y curl git g++ libpq-dev gcc net-tools iputils-ping netcat-openbsd
    pip install --no-cache-dir --no-compile --upgrade pip
    pip install --no-cache-dir --no-compile -r /app/requirements.txt
    rm /app/requirements.txt
EOT

WORKDIR /app

CMD ["sh", "startup.sh"]

EXPOSE 8000