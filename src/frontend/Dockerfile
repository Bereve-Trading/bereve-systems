# syntax=docker/dockerfile-upstream:master-labs

FROM node:trixie-slim

ARG ENVIRON
ENV ENVIRON=${ENVIRON}

COPY . /app

RUN <<EOT
    apt update
    apt install -y curl git net-tools iputils-ping netcat-openbsd
    cd /app
    npm install -g npm@latest
    npm install
    npm run build
EOT

WORKDIR /app

CMD ["sh", "startup.sh"]

EXPOSE 3000