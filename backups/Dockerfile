FROM alpine:3.20

RUN apk add --no-cache \
    sqlite \
    mariadb-client \
    curl \
    tzdata

ENV TZ=Europe/Moscow

WORKDIR /backup

COPY crontab /etc/crontabs/root
COPY backup.sh ./backup.sh
RUN chmod +x ./backup.sh

# Один прогон при старте, дальше расписание держит crond (PID 1)
CMD ["sh", "-c", "/backup/backup.sh >> /proc/self/fd/1 2>&1; exec crond -f -l 2 -L /dev/stdout"]
