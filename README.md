# OntoRAG

OntoRAG строит граф знаний из PDF по заданной онтологии. Система извлекает сущности и связи, группирует их в сообщества и отвечает на вопросы со ссылками на исходные документы. GraphRAG использует Neo4j с Graph Data Science и APOC, Docling для обработки PDF и vLLM для генерации.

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

Режим `global` объединяет векторный поиск по фрагментам документов с подбором текстовых выжимок сообществ. Режим `local_ppr` использует Personalized PageRank, чтобы найти фрагменты и связи в окрестности сущностей. Режим `hybrid` применяет все три стратегии. Список документов выводит `doc-list`. Для подробностей используйте `doc-info 01_document.pdf --show-chunks` или `community-info`.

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
uv run --locked streamlit run src/presentation/streamlit/app.py
```
