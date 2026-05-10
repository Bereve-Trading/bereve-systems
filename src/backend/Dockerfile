# syntax=docker/dockerfile-upstream:master-labs

FROM python:3.14-slim-trixie

ARG ENVIRON
ENV ENVIRON=${ENVIRON}

ARG DJANGO_SECRET_KEY
ENV DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY}

ARG DISCORD_AUTH_TOKEN
ENV DISCORD_AUTH_TOKEN=${DISCORD_AUTH_TOKEN}

ARG DISCORD_GUILD_ID
ENV DISCORD_GUILD_ID=${DISCORD_GUILD_ID}

ARG DISCORD_ASIA_CHANNEL_ID
ENV DISCORD_ASIA_CHANNEL_ID=${DISCORD_ASIA_CHANNEL_ID}

ARG DISCORD_LONDON_CHANNEL_ID
ENV DISCORD_LONDON_CHANNEL_ID=${DISCORD_LONDON_CHANNEL_ID}

ARG DISCORD_NY_CHANNEL_ID
ENV DISCORD_NY_CHANNEL_ID=${DISCORD_NY_CHANNEL_ID}

ARG DISCORD_TREE_BOT_ID
ENV DISCORD_TREE_BOT_ID=${DISCORD_TREE_BOT_ID}

ARG DISCORD_TREE_CHANNEL_ID
ENV DISCORD_TREE_CHANNEL_ID=${DISCORD_TREE_CHANNEL_ID}

ENV DJANGO_SETTINGS_MODULE=config.settings

COPY . /app

RUN <<EOT
    apt update
    apt install -y curl git g++ libpq-dev gcc net-tools iputils-ping netcat-openbsd
    pip install --no-cache-dir --no-compile --upgrade pip
    pip install --no-cache-dir --no-compile -r /app/requirements.txt
    rm /app/requirements.txt
    playwright install --with-deps chromium
EOT

WORKDIR /app

CMD ["sh", "startup.sh"]

EXPOSE 8000