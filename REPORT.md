# Отчёт по практике 7

Репозиторий: https://github.com/Nionk/mlops-iris-kolosov
Pull Request: https://github.com/Nionk/mlops-iris-kolosov/pull/1

Версии в CI: Python 3.12.7, Poetry 2.5.1, Docker на ubuntu-24.04.

Runner и сборка Docker: GitHub-hosted VM ubuntu-24.04 с локальным Docker daemon, сборка идёт напрямую через docker build. В GitLab при использовании Docker-in-Docker нужен privileged mode, чтобы запустить Docker daemon внутри контейнера.

Этапы и зависимости: lint и test запускаются параллельно, после них запускается docker (needs: lint, test), после docker только на тегах v*.*.* запускается publish (needs: docker).

Первый диагностический pipeline (c11255a): https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49105114621
Последний успешный pipeline в main (5f24d1dc9923d745a81c3c10566bbd2ac7077c32): https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49107223976

Намеренные падения (задание 7):
- Ruff (0a16993): https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49106420965 — добавлен лишний import sys в app/api.py (F401), lint упал, docker пропущен. Исправлено удалением импорта в ade127a.
- pytest (8c49a05): https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49106630058 — в tests/test_api.py ожидание status изменено на broken, test упал, docker пропущен, артефакт test-reports сохранён. Исправлено возвратом ok в 3e002d9.

Отчёты JUnit и покрытия (артефакт test-reports: reports/junit.xml, reports/coverage.xml, reports/htmlcov/, покрытие app 93.33% при пороге 80%):
- Успешный запуск main: https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49107223976/artifacts/16673765657
- Упавший запуск pytest: https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49106630058/artifacts/16672064820

Проверка cache (коммит 62965e0, https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49105444616):
- 1-й запуск без кэша: test 36 сек (success).
- 2-й запуск с кэшем: test 32 сек (success).
- 3-й запуск после очистки кэша в Actions -> Caches: test 35 сек (success).

Поведение pipeline по событиям:

| Событие | Pipeline | Jobs | Причина |
|---|---|---|---|
| Push в feature/ci до PR | Да (49105444616) | lint, test, docker | Триггер push для ветки feature/ci |
| PR feature/ci -> main | Да, 1 шт (49106848321) | lint, test, docker | Триггер pull_request на main, дубля нет |
| Слияние в main | Да (49107223976) | lint, test, docker | Триггер push на main |
| Тег v0.1.0 | Да (49107334325) | lint, test, docker, publish | Триггер tags v*.*.* и условие startsWith(refs/tags/v) |

Cache и artifacts: cache (.cache/pypoetry по poetry.lock) только ускоряет установку пакетов между запусками и может быть удалён без поломки CI. Artifacts (test-reports, iris-api-image) хранят результаты конкретной job для просмотра отчётов или передачи образа в publish.

Почему Docker-сборки без smoke test недостаточно: docker build проверяет только сборку слоёв и установку пакетов, но не проверяет, что контейнер запускается под не-root, читает модель из volume и отвечает 200 на /health с нужной версией модели.

Дополнительное задание (GHCR):
- Tag pipeline v0.1.0: https://github.com/Nionk/mlops-iris-kolosov/actions/runs/49107334325
- Образ и теги: ghcr.io/nionk/mlops-iris-kolosov:v0.1.0, ghcr.io/nionk/mlops-iris-kolosov:5f24d1d
