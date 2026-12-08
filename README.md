# OntoRAG

OntoRAG строит граф знаний из PDF по заданной онтологии. Система извлекает сущности и связи, группирует их в сообщества и отвечает на вопросы со ссылками на исходные документы. GraphRAG использует Neo4j с Graph Data Science и APOC, Docling для обработки PDF и vLLM для генерации.

## Оглавление

- [Запуск в Docker](#запуск-в-docker)
- [Индексация и поиск](#индексация-и-поиск)
- [Основные команды](#основные-команды)
  - [Инициализация и онтология](#инициализация-и-онтология)
  - [Работа с документами](#работа-с-документами)
  - [Построение и аналитика сообществ](#построение-и-аналитика-сообществ)
  - [Вопросы и режимы поиска](#вопросы-и-режимы-поиска)
  - [Очистка базы](#очистка-базы)
- [Админка Streamlit](#админка-streamlit)
- [API и Open WebUI](#api-и-open-webui)
- [Оценка ответов](#оценка-ответов)
- [Локальная разработка](#локальная-разработка)
- [Структура проекта](#структура-проекта)

## Запуск в Docker

Понадобятся Git, Python 3.12, uv, Docker с Compose и совместимая с vLLM видеокарта NVIDIA. Первый запуск загружает образы, модель генерации, модели представлений и компоненты обработки PDF. [Установка uv](https://docs.astral.sh/uv/)

Docker должен иметь доступ к GPU через NVIDIA Container Toolkit в Linux или через Docker Desktop с WSL2 в Windows. [Настройка GPU в Linux](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), [настройка GPU в Windows](https://docs.docker.com/desktop/features/gpu/).

Все команды выполняются из корня репозитория. Скопируйте настройки в `.env`, если файл ещё не существует.

**Linux**

```bash
cp -n .env.example .env
```

**PowerShell**

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Загрузите модель и запустите сервисы.

```bash
uv sync --locked
uv run --locked python -m scripts.download_model
docker compose up -d --build --wait
docker compose ps
```

Скрипт загружает Gemma 4 E4B в формате FP8 E4M3 в `models/gemma-4-e4b-fp8` и проверяет контрольные суммы. Веса занимают около 12 ГБ. Флаг `--dry-run` выводит параметры без скачивания, а `--check` проверяет уже скачанные файлы. [Закреплённая ревизия модели](https://huggingface.co/axteam/gemma-4-E4B-it-FP8-dynamic/tree/9e8f7be59df2ed8b164c2878e59eb2a16beba0ec)

По умолчанию vLLM 0.32.0 использует контекст до 20 000 токенов и выгрузку до 8 ГиБ весов в оперативную память. Требования к памяти зависят от оборудования и настроек `VLLM_MAX_MODEL_LEN`, `VLLM_GPU_MEMORY_UTILIZATION` и `VLLM_CPU_OFFLOAD_GB` в `.env`.

| Сервис | Адрес с хоста |
| --- | --- |
| GraphRAG API | [localhost:8001/docs](http://localhost:8001/docs) |
| vLLM | `http://localhost:8000/v1` |
| Neo4j | [localhost:7474](http://localhost:7474), Bolt `bolt://localhost:7687` |
| Open WebUI, профиль `ui` | [localhost:3000](http://localhost:3000) |

API-контейнер работает от UID 10001. Compose хранит данные Neo4j, загруженные PDF и кэш моделей API в именованных томах проекта `ontorag`.

## Индексация и поиск

На пустой базе импортируйте русскоязычную онтологию, проиндексируйте корпус и постройте сообщества.

```bash
docker compose exec api python main.py init-ontology alpha_ontology.ttl
docker compose exec api python -m scripts.ingest_corpus
docker compose exec api python main.py build-communities --algo leiden --min-size 3
```

Для русскоязычной онтологии используйте отдельную пустую базу или новый том Neo4j. Если старая база содержит английские имена классов и предикатов, сохраните её и заново проиндексируйте документы в новой базе. `import-ontology` добавляет элементы к существующей схеме.

В [`corpus/documents/`](corpus/documents/) есть 11 PDF с короткими именами, пригодными для Linux. [Манифест корпуса](corpus/manifest.json) связывает их с исходными именами и содержит SHA-256 каждого файла. `python -m scripts.ingest_corpus --verify-only` проверяет файлы без индексации.

```bash
docker compose exec api python main.py ask "Как обеспечивается банковская тайна?" --mode global
docker compose exec api python main.py ask "Как обеспечивается банковская тайна?" --mode local_ppr
docker compose exec api python main.py ask "Как обеспечивается банковская тайна?" --mode hybrid
```

Подробности команд и доступные параметры приведены ниже.

## Основные команды

Команды выполняются из корня репозитория после запуска сервисов через `docker compose up -d --build --wait`. Префикс `docker compose exec api python main.py` запускает CLI внутри работающего API-контейнера с его настройками и томом загруженных файлов. Пути в аргументах относятся к файловой системе контейнера; рабочий каталог — `/app`.

Общая справка и параметры отдельной команды:

```bash
docker compose exec api python main.py --help
docker compose exec api python main.py build-communities --help
```

### Инициализация и онтология

Для новой базы рекомендуется инициализация из русскоязычного TTL. Команда создаёт графовые и векторные индексы и импортирует онтологию:

```bash
docker compose exec api python main.py init-ontology alpha_ontology.ttl
```

Если в базе уже есть классы, команда предложит использовать `import-ontology`. Флаг `--force` (`-f`) разрешает добавление онтологии в непустую схему; он не очищает базу и не переводит старые английские имена на русский.

Альтернативный способ — базовый T-Box из Python-описаний. Выберите его вместо `init-ontology`, если нужен именно этот набор классов и отношений:

```bash
docker compose exec api python main.py seed-tbox
docker compose exec api python main.py seed-tbox --show
docker compose exec api python main.py seed-tbox --force --show
```

`--show` (`-s`) выводит классы и отношения, `--force` (`-f`) повторно сохраняет все базовые элементы, включая уже существующие.

Для добавления классов и отношений из TTL в существующую схему:

```bash
docker compose exec api python main.py import-ontology alpha_ontology.ttl
```

Собственный TTL сначала скопируйте с хоста в контейнер, затем передайте путь внутри контейнера:

```bash
docker compose cp ./ontology.ttl api:/tmp/ontology.ttl
docker compose exec api python main.py import-ontology /tmp/ontology.ttl
```

Экспорт актуального T-Box в Turtle/OWL для открытия в Protégé и копирование результата на хост:

```bash
docker compose exec api python main.py export-ontology -o /app/data/ontology/export.ttl
docker compose cp api:/app/data/ontology/export.ttl ./ontology-export.ttl
```

`--output` (`-o`) задаёт путь к файлу, по умолчанию `data/ontology/gr_a3_ontology.ttl`. Для перезаписи существующего файла добавьте `--force` (`-f`):

```bash
docker compose exec api python main.py export-ontology -o /app/data/ontology/export.ttl --force
```

Каталог `/app/data/ontology` находится в файловой системе контейнера: скопируйте экспорт на хост до пересоздания контейнера.

### Работа с документами

Индексация одного PDF из встроенного корпуса:

```bash
docker compose exec api python main.py ingest corpus/documents/01_document.pdf
```

Для своего PDF скопируйте файл с хоста во временный каталог контейнера. `ingest` сохранит рабочую копию в томе `uploads` и запустит индексацию:

```bash
docker compose cp "./устав.pdf" api:/tmp/ustav.pdf
docker compose exec api python main.py ingest /tmp/ustav.pdf
```

В этом примере документ будет сохранён под именем `ustav.pdf`. Для просмотра или удаления используйте сохранённое имя из `doc-list`, без пути к файлу.

Список документов со статистикой чанков, сущностей, связей и сообществ:

```bash
docker compose exec api python main.py doc-list
```

Сводка по документу и подробный вывод с текстами чанков, извлечёнными сущностями и связями:

```bash
docker compose exec api python main.py doc-info 01_document.pdf
docker compose exec api python main.py doc-info 01_document.pdf --show-chunks
```

Короткий вариант `--show-chunks` — `-c`.

Удаление документа из графа и хранилища:

```bash
docker compose exec api python main.py delete-doc 01_document.pdf
```

Команда удаляет чанки документа, связанные с ними данные и сущности, которые встречались только в нём. Общие сущности сохраняются. Рабочая копия PDF удаляется из `data/uploads`; исходный файл в `corpus/documents` или на хосте остаётся.

### Построение и аналитика сообществ

После индексации документов постройте сообщества и сгенерируйте их текстовые выжимки:

```bash
docker compose exec api python main.py build-communities
docker compose exec api python main.py build-communities --algo leiden --min-size 3 --show
```

| Параметр | По умолчанию | Назначение |
| --- | --- | --- |
| `--algo`, `-a` | `leiden` | Алгоритм обнаружения сообществ: `leiden` или `louvain` |
| `--min-size` | `3` | Минимальный размер сообщества; меньшие сообщества удаляются из результатов |
| `--no-summaries` | выключен | Пропустить генерацию текстовых выжимок через LLM |
| `--force`, `-f` | выключен | Пересоздать проекцию графа, пересчитать сообщества и заново сгенерировать выжимки, если генерация включена |
| `--show`, `-s` | выключен | Показать сообщества после построения |

Примеры выбора Louvain без генерации выжимок и полной пересборки после изменения графа:

```bash
docker compose exec api python main.py build-communities --algo louvain --min-size 3 --no-summaries
docker compose exec api python main.py build-communities --force --show
```

Список всех сообществ с ID, названием, числом узлов и описанием:

```bash
docker compose exec api python main.py community-info
```

Для подробной аналитики подставьте ID из списка вместо `0`:

```bash
docker compose exec api python main.py community-info 0
docker compose exec api python main.py community-info 0 --limit-nodes 20 --limit-edges 15
```

Вывод включает число вершин и связей, плотность, узлы-ядра и мосты, доминирующие типы сущностей, документы-источники, узлы и связи сообщества. `--limit-nodes` (`-n`) и `--limit-edges` (`-e`) ограничивают вывод узлов и связей; по умолчанию оба лимита равны `10`.

### Вопросы и режимы поиска

```bash
docker compose exec api python main.py ask "Как обеспечивается банковская тайна?"
docker compose exec api python main.py ask "Как обеспечивается банковская тайна?" --mode hybrid --top-k 15
```

`--mode` (`-m`) выбирает режим поиска; по умолчанию `hybrid`.

| Режим | Как подбирается контекст |
| --- | --- |
| `local` | Векторный поиск по фрагментам документов |
| `global` | Векторный поиск по фрагментам и подбор текстовых выжимок сообществ |
| `local_ppr` | Personalized PageRank для поиска фрагментов и связей в окрестности сущностей |
| `hybrid` | Объединение всех трёх стратегий: векторного поиска, сообществ и PPR |

`--top-k` (`-k`), по умолчанию `10`, задаёт лимит результатов поиска, передаваемый стратегиям. Это не число уникальных PDF: один документ может дать несколько фрагментов, а гибридный режим объединяет результаты нескольких стратегий. Ответ сопровождается источниками с именами файлов, страницами, индексами чанков и оценками релевантности.

### Очистка базы

Полное удаление данных Neo4j с интерактивным подтверждением:

```bash
docker compose exec api python main.py drop-db
```

Для выполнения без запроса подтверждения используется `--force` (`-f`):

```bash
docker compose exec api python main.py drop-db --force
```

Команда удаляет все узлы и связи, включая документы, сущности, сообщества и T-Box. PDF в томе `uploads` остаются. После очистки заново выполните инициализацию онтологии, индексацию и построение сообществ.

## Админка Streamlit

Админка позволяет загружать и удалять PDF, смотреть чанки и статистику, задавать вопросы, строить и анализировать сообщества, импортировать и экспортировать онтологию и очищать базу. Она обращается к Neo4j, LLM и хранилищу файлов напрямую через зависимости приложения.

После запуска основного Compose-проекта откройте второй терминал в корне репозитория и запустите Streamlit в отдельном контейнере на основе сервиса `api`:

```bash
docker compose run --rm --no-deps -p 127.0.0.1:8501:8501 api python -m streamlit run src/presentation/streamlit/app.py --server.address 0.0.0.0 --server.port 8501
```

Откройте [админку на localhost:8501](http://localhost:8501). Контейнер использует сеть, переменные окружения, том PDF `uploads` и кэш моделей сервиса `api`, поэтому работает с теми же данными. `--no-deps` предполагает, что Neo4j и vLLM уже запущены; `--rm` удаляет временный контейнер после остановки. Остановить админку можно через `Ctrl+C` в её терминале. Данные в именованных томах сохраняются.

Для разработки можно запустить Streamlit на хосте:

```bash
uv sync --locked
uv run --locked streamlit run src/presentation/streamlit/app.py --server.address 127.0.0.1 --server.port 8501
```

Для этого `.env` должен указывать на опубликованные порты Neo4j и vLLM (`localhost`), как в `.env.example`. При изменении `VLLM_PORT`, `VLLM_SERVED_MODEL` или `VLLM_API_KEY` согласуйте `LLM__BASE_URL`, `LLM__MODEL_NAME` и `LLM__API_KEY`. При таком запуске PDF хранятся в локальном `data/uploads`, а Docker API использует именованный том. Для совместного управления документами API и админкой используйте запуск админки в Docker выше.

## API и Open WebUI

В [Swagger UI](http://localhost:8001/docs) можно вызвать `POST /v1/chat/completions` с таким телом запроса.

```json
{
  "messages": [
    {"role": "user", "content": "Как обеспечивается банковская тайна?"}
  ],
  "search_mode": "local_ppr",
  "top_k": 10
}
```

В ответе `choices` содержит ответ модели, `sources` содержит ссылки на документы и страницы, `retrieved_contexts` содержит фактический текст контекста, переданный модели.

Чтобы добавить интерфейс чата, запустите профиль `ui`, откройте [Open WebUI](http://localhost:3000) и выберите GraphRAG-ассистента. Сервис Pipelines доступен Open WebUI внутри Compose по адресу `http://pipelines:9099`.

```bash
docker compose --profile ui up -d
```

## Оценка ответов

Репозиторий [`langfuse-testing`](https://github.com/Volodya1000/langfuse-testing) содержит оценочный стенд, отдельную конфигурацию и 110 вопросов с эталонными ответами по 11 документам. Стенд можно запустить на хосте или в Docker по его README. В качестве ключа судьи `JUDGE_API_KEY` укажите значение `VLLM_API_KEY` из конфигурации OntoRAG.

### Langfuse

Для хранения датасетов и результатов оценки доступен стек Langfuse 3. Сначала запустите основной Compose-проект, чтобы он создал сеть `ontorag_default`. К ней подключаются веб-сервис Langfuse и контейнер оценочного стенда. Скопируйте шаблон в `langfuse/.env`. Если файл уже существует, добавьте в него недостающие параметры из шаблона. [Настройки Langfuse](langfuse/.env.example)

**Linux**

```bash
cp -n langfuse/.env.example langfuse/.env
```

**PowerShell**

```powershell
if (!(Test-Path langfuse/.env)) { Copy-Item langfuse/.env.example langfuse/.env }
```

```bash
docker compose --env-file langfuse/.env -f langfuse/docker-compose.yaml up -d --wait
```

При первом старте на пустой базе Langfuse создаёт проект и пользователя из `LANGFUSE_INIT_*`. Откройте [Langfuse](http://localhost:3001) и войдите с `LANGFUSE_INIT_USER_EMAIL` и `LANGFUSE_INIT_USER_PASSWORD` из `langfuse/.env`. Эти параметры предназначены для локального запуска.

Для работы со стендом укажите в его `.env` адрес `LANGFUSE_HOST=http://localhost:3001` при запуске на хосте или `DOCKER_LANGFUSE_HOST=http://langfuse-web:3000` при запуске в Docker. Скопируйте `LANGFUSE_INIT_PROJECT_PUBLIC_KEY` и `LANGFUSE_INIT_PROJECT_SECRET_KEY` в `LANGFUSE_PUBLIC_KEY` и `LANGFUSE_SECRET_KEY` соответственно. Если проект уже существует, используйте его действующие ключи. Команду импорта датасета запускайте из каталога оценочного стенда.

```bash
uv run --locked python -m import_dataset
```

## Локальная разработка

Для команд на хосте запустите Neo4j и vLLM и проверьте параметры подключения в `.env`. Можно оставить эти сервисы в Docker и запускать Python на хосте.

```bash
uv sync --locked
uv run --locked python main.py --help
uv run --locked python -m uvicorn src.presentation.api.main:app --reload --host 127.0.0.1 --port 8001
uv run --locked pytest -m unit
uv run --locked ruff check .
```

Для запуска API на хосте освободите порт 8001. Интеграционные тесты используют Docker.

```bash
uv run --locked pytest -m integration
```

Все тесты с подробным выводом:

```bash
uv run --locked pytest -v
```

Автоматическое исправление замечаний Ruff и форматирование:

```bash
uv run --locked ruff check . --fix
uv run --locked ruff format .
```

Для запуска CLI на хосте замените `docker compose exec api python main.py` на `uv run --locked python main.py`, используя пути к файлам на хосте и настройки подключения из `.env`. У такого запуска своё локальное хранилище `data/uploads`, как у Streamlit на хосте.

## Структура проекта

- `src/domain/` — модели, интерфейсы, онтология и бизнес-правила.
- `src/application/` — сценарии работы, сервисы и пайплайны.
- `src/infrastructure/` — LLM, embeddings, Docling, стратегии поиска и графовая аналитика.
- `src/persistence/` — хранение данных в Neo4j.
- `src/presentation/` — CLI (Typer), REST API (FastAPI) и админка Streamlit.
- `scripts/` — скачивание модели и индексация корпуса.
- `corpus/` — исходные PDF и манифест контрольных сумм.
- `tests/` — модульные и интеграционные тесты.
