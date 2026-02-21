FROM node:trixie-slim

COPY . /app

RUN <<EOT
    apt update
    apt install -y curl git net-tools iputils-ping netcat-openbsd
    cd /app
    npm install
    npm run build
EOT

WORKDIR /app

CMD ["sh", "startup.sh"]

EXPOSE 3000