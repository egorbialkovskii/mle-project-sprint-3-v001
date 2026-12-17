# Запуск сервиса оценки квартир

Команды выполняются из корня репозитория. Примеры используют стандартные порты из `services/.env`.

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

В ответ придёт JSON с `user_id` и оценкой в рублях в поле `prediction`. Поля площади кухни и жилой части принимают `null`, когда значения неизвестны. Для воспроизведения обучения из подготовленных CSV можно выполнить `python -m services.ml_service.train data`. Сервис использует готовый артефакт из репозитория.

## Этап 2. Контейнеризация микросервиса

Перед запуском освободите порт 8000, если на нём ещё работает Uvicorn из этапа 1.

```bash
docker image build -f Dockerfile_ml_service -t apartment-price:local .
docker container run -d --name apartment-price --env-file services/.env \
  -p 127.0.0.1:8000:8000 apartment-price:local
```

Выполните запрос `curl` к `/predict` из этапа 1. После проверки остановите и удалите контейнер командой `docker container rm -f apartment-price`.

## Этап 3. Запуск сервисов для системы мониторинга

```bash
docker compose --env-file services/.env up -d --build
docker compose --env-file services/.env ps
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/metrics
```

- FastAPI и Swagger доступны на `http://127.0.0.1:8000/docs`.
- Prometheus доступен на `http://127.0.0.1:9090`. На странице `/targets` проверьте состояние `ml_service`.
- Grafana доступна на `http://127.0.0.1:3000`. При первом входе используются стандартные учебные логин и пароль `admin`. Grafana предложит сменить пароль.
- При запуске на удалённой ВМ выполните на Mac команду `ssh -N -L 8000:127.0.0.1:8000 -L 9090:127.0.0.1:9090 -L 3000:127.0.0.1:3000 study-vm` и держите этот терминал открытым.
- Для остановки стека выполните `docker compose --env-file services/.env down`.

## Этап 4. Построение дашборда для мониторинга

Откройте Grafana → Dashboards → New → Import, загрузите `dashboard.json` и нажмите Import. Источник Prometheus уже настроен в Compose.

```bash
python3 -m services.ml_service.load --url http://127.0.0.1:8000 --requests 180
```

Оставьте дашборд открытым на диапазоне последних 15 минут. Примерно раз в двадцать запросов скрипт отправляет ошибочный этаж, поэтому на панели HTTP-запросов появляются ответы 422. После двух сборов метрик Prometheus графики начнут заполняться.
