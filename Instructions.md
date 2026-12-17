# Запуск сервиса оценки квартир

Скачайте проект и откройте его папку в терминале.

```bash
git clone https://github.com/egorbialkovskii/mle-project-sprint-3-v001.git
cd mle-project-sprint-3-v001
```

Для первого этапа нужен Python 3.10, для второго и третьего — Docker. Для третьего этапа также нужен Docker Compose.

## Этап 1. Написание FastAPI-микросервиса

```bash
python3.10 -m venv .venv-service
source .venv-service/bin/activate
python -m pip install -r services/ml_service/requirements.txt
uvicorn services.ml_service.main:app --host 127.0.0.1 --port 8000
```

Swagger открыт на `http://127.0.0.1:8000/docs`. Запрос отправляется из второго терминала.

```bash
curl -fsS http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"user_id":1,"floor":5,"is_apartment":0,"kitchen_area":10,"living_area":32,"rooms":2,"total_area":54,"build_year":2005,"building_type_int":4,"latitude":55.75,"longitude":37.61,"ceiling_height":2.7,"flats_count":120,"floors_total":12,"has_elevator":1}'
```

В ответе `user_id` — номер пользователя, а `prediction` — стоимость квартиры в рублях. Если площадь кухни или жилая площадь неизвестна, передайте `null`.

## Этап 2. Контейнеризация микросервиса

Перед запуском освободите порт 8000, если на нём ещё работает Uvicorn из этапа 1.

```bash
docker image build -f Dockerfile_ml_service -t apartment-price:local .
docker container run -d --name apartment-price --env-file services/.env \
  -p 127.0.0.1:8000:8000 apartment-price:local
curl -fsS --retry 30 --retry-all-errors --retry-delay 1 http://127.0.0.1:8000/health
```

Выполните запрос `curl` к `/predict` из этапа 1. После проверки остановите и удалите контейнер:

```bash
docker container stop apartment-price
docker container rm apartment-price
```

## Этап 3. Запуск сервисов для системы мониторинга

```bash
docker compose --env-file services/.env up -d --build
docker compose --env-file services/.env ps
curl -fsS --retry 30 --retry-all-errors --retry-delay 1 http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/metrics
curl -fsS --retry 60 --retry-all-errors --retry-delay 1 http://127.0.0.1:3000/api/health
```

- FastAPI и Swagger доступны на `http://127.0.0.1:8000/docs`.
- Prometheus доступен на `http://127.0.0.1:9090`. На странице `/targets` у `ml_service` должен быть статус `UP`.
- Grafana доступна на `http://127.0.0.1:3000`. При первом входе используются стандартные учебные логин и пароль `admin`. Grafana предложит сменить пароль.
- При запуске на удалённой ВМ выполните на Mac команду `ssh -N -L 8000:127.0.0.1:8000 -L 9090:127.0.0.1:9090 -L 3000:127.0.0.1:3000 study-vm` и держите этот терминал открытым.
- Для остановки стека выполните `docker compose --env-file services/.env down`.

## Этап 4. Построение дашборда для мониторинга

Откройте Grafana → Dashboards → New → Import, загрузите `dashboard.json` и нажмите Import. Источник Prometheus уже настроен в Compose.

```bash
python3 -m services.ml_service.load --url http://127.0.0.1:8000 --requests 180
```

Скрипт отправит запросы к сервису. Подождите несколько секунд и обновите дашборд.
