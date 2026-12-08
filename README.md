# SkySSH

Приложение прогноза погоды + учебная инфраструктура в Docker Compose.

## Сервисы

| Сервис | Стек | Порт | Описание |
|---|---|---|---|
| frontend | React + nginx | 80 | UI, проксирует `/api/` на backend |
| backend | FastAPI + SQLite | — | API прогнозов (MET Norway), фоновое обновление раз в 6 ч |
| wordpress | PHP + Apache | **2280** | Отдельный сайт/блог на CMS WordPress |
| wordpress-db | MariaDB 11 | — | БД WordPress |
| adminer | Adminer (один PHP-файл) | **6767** | Веб-панель управления БД |
| backup | Alpine + cron | — | Ежедневные бэкапы в облако |

## Запуск

```bash
cp .env.example .env   # задать пароли и (опционально) токены облаков
docker compose up -d --build
```

- Приложение: http://localhost
- WordPress: http://localhost:2280 (первый запуск — мастер установки)
- Adminer: http://localhost:6767

### Adminer

- **MariaDB (WordPress):** движок `MySQL`, сервер `wordpress-db`, логин/пароль из `.env`.
- **SQLite (приложение):** движок `SQLite 3`, файл `/data/weather.db`.

### Бэкапы

Контейнер `backup` каждый день в 03:17 (Europe/Moscow):

1. `mysqldump` базы WordPress → **Яндекс.Диск** (папка `backups/`)
2. дамп SQLite (`sqlite3 .backup`) + архив `docker-compose.yml` и `.env` → **Dropbox** (папка `/backups`)

Лог: `docker logs skyssh-backup`. Ручной прогон: `docker compose exec backup /backup/backup.sh`.

Если токен не задан — шаг пропускается с записью в лог, контейнер не падает.

#### Как получить токены

**Яндекс.Диск:** открой https://yandex.ru/dev/disk/poligon/, нажми «Получить OAuth-токен», скопируй в `.env` в `YANDEX_TOKEN`.

**Dropbox:** https://www.dropbox.com/developers → «Create app» → Scoped access → «app folder», permission `files.content.write` → вкладка Permissions → «Generate access token» → в `.env` в `DROPBOX_TOKEN`.
