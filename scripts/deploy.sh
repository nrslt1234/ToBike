#!/usr/bin/env bash

set -euo pipefail
umask 077

# Основные пути
APP_DIR="/home/deploy/tobike"
BASE_DIR="/home/deploy/tobike-cd"

# SHA коммита, переданный GitHub Actions
REVISION="${1:-}"

# Определяем директорию текущего релиза
RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
RELEASE_ID="$(basename "$RELEASE_DIR")"

# Названия Docker-образов
NEW_IMAGE="tobike-api:$RELEASE_ID"
PREVIOUS_IMAGE="tobike-api:rollback-$RELEASE_ID"
ACTIVE_IMAGE="tobike-api:latest"


# Проверяем SHA и расположение релиза
if [[ ! "$REVISION" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Invalid commit SHA"
    exit 1
fi

if [[ ! "$RELEASE_ID" =~ ^[0-9a-f]{40}-[0-9]+-[0-9]+$ ]] ||
   [[ "$RELEASE_DIR" != "$BASE_DIR/releases/$RELEASE_ID" ]] ||
   [[ "$RELEASE_ID" != "$REVISION"-* ]]; then
    echo "Invalid release directory"
    exit 1
fi


# Запрещаем одновременное выполнение двух деплоев
exec 9>"$BASE_DIR/deploy.lock"
flock -w 600 9


# Все команды Compose используют существующий проект ToBike
compose() {
    docker compose \
        -p tobike \
        --project-directory "$APP_DIR" \
        --env-file "$APP_DIR/.env" \
        -f "$APP_DIR/compose.prod.yml" "$@"
}


# Проверяем доступность приложения через Nginx и HTTPS
smoke_test() {
    for ((attempt=1; attempt<=30; attempt++)); do

        if curl -fsS --max-time 5 \
            --resolve to-bike.ru:443:127.0.0.1 \
            https://to-bike.ru/health |
            grep -Eq '"status"[[:space:]]*:[[:space:]]*"ok"'; then

            echo "Smoke OK"
            return 0
        fi

        sleep 2
    done

    echo "Smoke failed"
    return 1
}


# Запускаем приложение из выбранного образа
deploy_image() {
    local image="$1"

    docker tag "$image" "$ACTIVE_IMAGE" || return 1

    compose up -d \
        --no-deps \
        --no-build \
        --pull never \
        --force-recreate api || return 1

    # Обновляем маршрутизацию Nginx
    compose exec -T nginx nginx -t || return 1
    compose exec -T nginx nginx -s reload || return 1

    smoke_test
}


# Получаем контрольные суммы файлов миграций
migration_fingerprint() {
    docker run --rm --network none \
        --entrypoint python "$1" -c '
from pathlib import Path
import hashlib

directory = Path("/app/migrations")

if not directory.is_dir():
    raise RuntimeError("Migrations directory not found")

files = [
    p for p in directory.rglob("*")
    if p.is_file()
    and "__pycache__" not in p.parts
    and p.suffix not in (".pyc", ".pyo")
]

files.append(Path("/app/alembic.ini"))

for path in sorted(files):
    print(path, hashlib.sha256(path.read_bytes()).hexdigest())
'
}


# Проверяем текущую конфигурацию
compose config --quiet


# Сохраняем образ работающего контейнера
CONTAINER_ID="$(compose ps -q api)"

if [[ -z "$CONTAINER_ID" ]]; then
    echo "Running API container not found"
    exit 1
fi

OLD_IMAGE_ID="$(docker inspect --format '{{.Image}}' "$CONTAINER_ID")"

docker tag "$OLD_IMAGE_ID" "$PREVIOUS_IMAGE"

printf '%s\n' "$PREVIOUS_IMAGE" > "$RELEASE_DIR/.previous-image"


# Запоминаем директорию предыдущего релиза
OLD_RELEASE=""

if [[ -L "$BASE_DIR/current" ]]; then
    OLD_RELEASE="$(readlink -f "$BASE_DIR/current")"
fi


# Собираем новый Docker-образ из проверенного коммита
echo "Building image $NEW_IMAGE"

docker build \
    --label "org.opencontainers.image.revision=$REVISION" \
    -t "$NEW_IMAGE" \
    "$RELEASE_DIR"

printf '%s\n' "$NEW_IMAGE" > "$RELEASE_DIR/.image"


# Пока нет резервных копий, запрещаем обновление миграций
OLD_MIGRATIONS="$(migration_fingerprint "$PREVIOUS_IMAGE")"
NEW_MIGRATIONS="$(migration_fingerprint "$NEW_IMAGE")"

if [[ "$OLD_MIGRATIONS" != "$NEW_MIGRATIONS" ]]; then
    echo "Database migrations changed. Deployment cancelled."
    exit 1
fi


# Запускаем новую версию
echo "Deploying $REVISION"

if deploy_image "$NEW_IMAGE"; then

    # Сохраняем ссылку на предыдущий успешный релиз
    if [[ -n "$OLD_RELEASE" ]]; then
        ln -sfn "$OLD_RELEASE" "$BASE_DIR/.previous.tmp"
        mv -Tf "$BASE_DIR/.previous.tmp" "$BASE_DIR/previous"
    fi

    # Отмечаем новый релиз как текущий
    ln -sfn "$RELEASE_DIR" "$BASE_DIR/.current.tmp"
    mv -Tf "$BASE_DIR/.current.tmp" "$BASE_DIR/current"

    echo "Deploy OK: $REVISION"

else

    # Сохраняем логи ошибки на сервере
    compose logs --tail=100 api \
        > "$RELEASE_DIR/deploy-error.log" 2>&1 || true

    echo "Deployment failed. Starting rollback."

    if deploy_image "$PREVIOUS_IMAGE"; then
        echo "Previous release restored"
    else
        echo "Rollback failed"
    fi

    exit 1

fi