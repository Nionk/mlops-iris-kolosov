Учебный проект по MLOps (практики 5–7): обучение, упаковка в Docker и дальнейшее развёртывание модели классификации Iris (`RandomForestClassifier`).
## Тесты

## Практика 5. Обучение модели в Docker

### Локальное окружение и тесты

Установка зависимостей (Python 3.12 + Poetry):

```bash
poetry install
poetry run pytest
```

Запуск автоматических тестов:
Результат: `6 passed`.

```bash
poetry run pytest -v
```
## Сборка и проверка образа

Результат:

```text
tests/test_training.py::test_creates_model_and_metrics PASSED            [ 16%]
tests/test_training.py::test_load_model_and_predict PASSED               [ 33%]
tests/test_training.py::test_rejects_zero_estimators PASSED              [ 50%]
tests/test_training.py::test_rejects_invalid_test_size[0] PASSED         [ 66%]
tests/test_training.py::test_rejects_invalid_test_size[1] PASSED         [ 83%]
tests/test_training.py::test_reads_env_params PASSED                     [100%]

6 passed
```

### Сборка и проверка Docker-образа

```bash
docker build -f Dockerfile.train -t iris-trainer:1.0 .
docker image inspect iris-trainer:1.0
docker image history iris-trainer:1.0
docker run --rm --entrypoint id iris-trainer:1.0
```

Фактические результаты проверок:
Результаты:

- `docker run --rm --entrypoint id iris-trainer:1.0`:
  ```text
  uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
  ```
  Контейнер запускается не от `root`.
- `id`:
```text
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
```

- Основные поля `docker image inspect iris-trainer:1.0`:
  ```text
  User=10001:10001
  WorkingDir=/app
  Cmd=[python train_model.py]
  Env=[... PYTHON_VERSION=3.12.7 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MODEL_DIR=/app/models MODEL_VERSION=1.0.0 N_ESTIMATORS=100 TEST_SIZE=0.3 RANDOM_STATE=42]
  Size=517198193
  ```
- `inspect`:
```text
User=10001:10001
WorkingDir=/app
Cmd=[python train_model.py]
PYTHON_VERSION=3.12.7
MODEL_DIR=/app/models, MODEL_VERSION=1.0.0, N_ESTIMATORS=100, TEST_SIZE=0.3, RANDOM_STATE=42
Size=517198193
```

- `docker image history iris-trainer:1.0` (слои сборки):
  ```text
  IMAGE          CREATED BY                                      SIZE
  88ebf50e5d8a   CMD ["python" "train_model.py"]                 0B
  <missing>      USER 10001:10001                                0B
  <missing>      COPY --chown=10001:10001 train_model.py ./      3.05kB
  <missing>      RUN groupadd --gid 10001 appuser ...            42.9kB
  <missing>      RUN poetry config virtualenvs.create false ...  322MB
  <missing>      COPY pyproject.toml poetry.lock ./              34kB
  <missing>      RUN pip install --no-cache-dir poetry==2.5.1    71.6MB
  <missing>      WORKDIR /app                                    0B
  <missing>      ENV PYTHONDONTWRITEBYTECODE=1 ...               0B
  ```
  Зависимости ставятся в отдельный кэшируемый слой до копирования `train_model.py`.
- `history`:
```text
CMD ["python" "train_model.py"]               0B
USER 10001:10001                              0B
COPY --chown=10001:10001 train_model.py ./    3.05kB
RUN groupadd ... && useradd ...               42.9kB
RUN poetry config ... && poetry install ...   322MB
COPY pyproject.toml poetry.lock ./            34kB
RUN pip install --no-cache-dir poetry==2.5.1  71.6MB
WORKDIR /app                                  0B
ENV ...                                       0B
```

### Запуск 1: параметры по умолчанию и именованный volume
## Запуск 1 (default + volume)

Создание хранилища, запуск обучения и проверка файлов после удаления контейнера (`--rm`):

```bash
docker volume create iris-models
docker run --rm -v iris-models:/app/models iris-trainer:1.0
docker run --rm -v iris-models:/app/models --entrypoint ls iris-trainer:1.0 -la /app/models
```

Результат запуска:

Результат:
```text
Model saved to /app/models/iris_random_forest.joblib
Metrics saved to /app/models/metrics.json
Accuracy: 0.8889
```

Файлы в volume `iris-models` после удаления контейнера:
Файлы в `iris-models`: `iris_random_forest.joblib` (154385 B), `metrics.json` (435 B). Отчёт: `reports/metrics-default.json`.

```text
-rw-r--r-- 1 appuser appuser 154385 Dec  8 21:23 iris_random_forest.joblib
-rw-r--r-- 1 appuser appuser    435 Dec  8 21:23 metrics.json
```
## Запуск 2 (другие параметры + bind mount)

Копия `metrics.json` сохранена в `reports/metrics-default.json`.

### Запуск 2: изменённые параметры и bind mount

Запуск с переопределением `N_ESTIMATORS` и `RANDOM_STATE` и монтированием локального каталога `models`:

```bash
docker run --rm -e N_ESTIMATORS=200 -e RANDOM_STATE=7 -v "${PWD}/models:/app/models" iris-trainer:1.0
ls models
```

Результат запуска:

Результат:
```text
Model saved to /app/models/iris_random_forest.joblib
Metrics saved to /app/models/metrics.json
Accuracy: 0.9556
```

Файлы в локальном каталоге `models/` после удаления контейнера:
Файлы в `models/`: `iris_random_forest.joblib` (299905 B), `metrics.json` (434 B). Отчёт: `reports/metrics-alternative.json`.

```text
iris_random_forest.joblib (299905 bytes)
metrics.json (434 bytes)
```
## Сравнение запусков

Копия `metrics.json` сохранена в `reports/metrics-alternative.json`.

### Сравнение запусков

| Параметр / метрика | Запуск 1 (`metrics-default.json`) | Запуск 2 (`metrics-alternative.json`) |
|---|---:|---:|
| Хранилище | volume `iris-models` | bind mount `./models` |
| `MODEL_VERSION` | `1.0.0` | `1.0.0` |
| `N_ESTIMATORS` | `100` | `200` |
| `TEST_SIZE` | `0.3` | `0.3` |
| `RANDOM_STATE` | `42` | `7` |
| `n_samples_train` / `n_samples_test` | `105` / `45` | `105` / `45` |
| `accuracy` | `0.8889` | `0.9556` |

Увеличение `N_ESTIMATORS` до 200 и изменение разбиения (`RANDOM_STATE=7`) дало более высокую точность на тестовой выборке (`0.9556` против `0.8889`).
| Запуск | N_ESTIMATORS | RANDOM_STATE | TEST_SIZE | accuracy |
|---|---:|---:|---:|---:|
| default (`reports/metrics-default.json`) | 100 | 42 | 0.3 | 0.8889 |
| alternative (`reports/metrics-alternative.json`) | 200 | 7 | 0.3 | 0.9556 |

## Практика 6. FastAPI-сервис

### Локальный запуск и тесты

```bash
poetry install --with test --no-root
poetry run python -m pytest -q
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Результат тестов: `16 passed` (6 тестов обучения + 10 тестов API).

### Сборка и запуск в Docker

```bash
docker build -t iris-api:1.0 .
docker run -d --name iris-api -p 8000:8000 -v iris-models:/app/models:ro iris-api:1.0
```

Проверка `HEALTHCHECK`:

```bash
docker ps --filter name=iris-api
```

```text
f5ef804ecf23   iris-api:1.0   "uvicorn app.main:ap…"   Up About a minute (healthy)   0.0.0.0:8000->8000/tcp   iris-api
```

### Примеры запросов

- `GET /health`:
```bash
curl -s http://127.0.0.1:8000/health
```
```json
{"status":"ok","model_version":"1.0.0"}
```

- `POST /api/v1/predict` (с `X-Request-ID`):
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: demo-req-2" \
  -d '{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2}'
```
```json
{"predicted_class":0,"class_name":"setosa","probabilities":[1.0,0.0,0.0],"model_version":"1.0.0","latency_ms":8.335}
```

Соответствующая запись в логах контейнера (`docker logs iris-api`):
```json
{"request_id": "demo-req-2", "method": "POST", "path": "/api/v1/predict", "status_code": 200, "latency_ms": 12.984}
```

- `POST /api/v1/predict-batch`:
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/predict-batch \
  -H "Content-Type: application/json" \
  -d '{"items":[{"sepal_length":5.1,"sepal_width":3.5,"petal_length":1.4,"petal_width":0.2},{"sepal_length":6.3,"sepal_width":3.3,"petal_length":6.0,"petal_width":2.5}]}'
```
```json
{"predictions":[{"predicted_class":0,"class_name":"setosa","probabilities":[1.0,0.0,0.0]},{"predicted_class":2,"class_name":"virginica","probabilities":[0.0,0.0,1.0]}],"model_version":"1.0.0","latency_ms":10.304}
```

- Swagger UI: `http://127.0.0.1:8000/docs` (код `200`).

### Метрики

Эндпоинт `GET /metrics`:

```bash
curl -s http://127.0.0.1:8000/metrics
```
```json
{"requests_total":113,"avg_latency_ms":87.578}
```

### Нагрузочный тест

```bash
poetry run python load_test.py --requests 100 --concurrency 10
```

```text
Requests: 100
Concurrency: 10
Errors: 0 (0.00%)
Latency avg: 9055.00 ms
Latency p50: 7096.69 ms
Latency p95: 15751.13 ms
Latency max: 16269.61 ms
```

Вывод: при 100 запросах и параллелизме 10 ошибок нет (`0.00%`), но на стороне клиента растёт задержка ожидания в очереди, так как сервис работает в один воркер `uvicorn` и `RandomForest` блокирует поток на время инференса. Для ускорения под нагрузкой можно увеличить число воркеров (`--workers`) или использовать батч-эндпоинт `/api/v1/predict-batch`.
