# Мониторинг конкурентов — AI-ассистент

MVP-приложение для конкурентного анализа с поддержкой текста, изображений и автоматического парсинга сайтов через **Selenium + Chrome**. Результаты формируются с помощью языковых моделей через [ProxyAPI](https://proxyapi.ru/) (OpenAI-совместимый API).

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![Selenium](https://img.shields.io/badge/Selenium-4.15+-orange.svg)

---

## Содержание

- [Возможности](#возможности)
- [Архитектура](#архитектура)
- [Требования](#требования)
- [Установка](#установка)
- [Конфигурация](#конфигурация)
- [Запуск](#запуск)
- [Использование](#использование)
- [Парсинг сайтов (Selenium)](#парсинг-сайтов-selenium)
- [API](#api)
- [Структура проекта](#структура-проекта)
- [Десктопное приложение](#десктопное-приложение)
- [Устранение неполадок](#устранение-неполадок)
- [Дополнительная документация](#дополнительная-документация)

---

## Возможности

| Модуль | Описание |
|--------|----------|
| **Анализ текста** | Структурированный разбор текстов конкурентов: сильные/слабые стороны, УТП, рекомендации, резюме |
| **Анализ изображений** | Vision-анализ баннеров, скриншотов, упаковки: описание, маркетинговые инсайты, оценка стиля (0–10) |
| **Парсинг сайта** | Selenium открывает страницу в Chrome, делает скриншот, собирает весь видимый контент и передаёт в AI |
| **История** | Последние 10 запросов сохраняются в `history.json` |

Интерфейсы:
- **Веб** — `frontend/` (Vanilla JS, тёмная тема)
- **Десктоп** — `desktop/` (PyQt6, см. [desktop/README.md](desktop/README.md))

---

## Архитектура

```mermaid
flowchart TB
    subgraph clients [Клиенты]
        Web[Веб-интерфейс]
        Desktop[Desktop PyQt6]
    end

    subgraph backend [Backend FastAPI]
        API[main.py API]
        OpenAI[openai_service]
        Parser[parser_service]
        History[history_service]
    end

    subgraph external [Внешние сервисы]
        Chrome[Google Chrome + ChromeDriver]
        ProxyAPI[ProxyAPI OpenAI API]
    end

    Web --> API
    Desktop --> API
    API --> OpenAI
    API --> Parser
    API --> History
    Parser --> Chrome
    OpenAI --> ProxyAPI
    History --> JSON[(history.json)]
```

### Поток парсинга сайта

```
URL → Selenium (headless Chrome)
        ├─ Скриншот PNG (в памяти)
        ├─ title, meta description
        ├─ заголовки h1–h3
        └─ полный видимый текст body (до 15 000 символов)
              ↓
      Vision API: скриншот + текстовый контекст
              ↓
      CompetitorAnalysis (JSON)
```

> **Важно:** скриншот **не сохраняется на диск** — он существует только в памяти во время запроса и отправляется в AI. В логах терминала отображается только размер файла (KB).

---

## Требования

### Обязательно

- **Python 3.9+**
- **Google Chrome** — браузер должен быть установлен в системе
- **Ключ ProxyAPI** — [получить на proxyapi.ru](https://proxyapi.ru/)
- Стабильное **интернет-соединение**

### Автоматически при первом парсинге

- **ChromeDriver** — скачивается через `webdriver-manager` при первом запуске Selenium

### Опционально

- **PyQt6** — только для десктопного приложения (`desktop/requirements.txt`)

---

## Установка

### 1. Клонирование и виртуальное окружение

```bash
cd competitor-monitor   # или путь к вашему проекту

python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Windows (CMD)
venv\Scripts\activate.bat

# Linux / macOS
source venv/bin/activate
```

### 2. Зависимости

```bash
pip install -r requirements.txt
```

Основные пакеты из `requirements.txt`:

| Пакет | Назначение |
|-------|------------|
| `fastapi`, `uvicorn` | HTTP API и сервер |
| `openai` | Клиент ProxyAPI (OpenAI-совместимый) |
| `selenium`, `webdriver-manager` | Парсинг через Chrome |
| `pydantic`, `pydantic-settings` | Схемы и настройки |
| `python-dotenv` | Переменные окружения |
| `Pillow` | Работа с изображениями |

### 3. Переменные окружения

Скопируйте шаблон и заполните ключ API:

```bash
# Windows
copy env.example.txt .env

# Linux / macOS
cp env.example.txt .env
```

Минимальный `.env`:

```env
PROXY_API_KEY=ваш_ключ_proxyapi
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
```

> Не коммитьте файл `.env` в репозиторий — в нём секретные ключи.

---

## Конфигурация

Настройки задаются в `.env` и в `backend/config.py` (класс `Settings`).

| Параметр | По умолчанию | Описание |
|----------|--------------|----------|
| `PROXY_API_KEY` | — | API-ключ ProxyAPI (обязательно) |
| `OPENAI_MODEL` | `gpt-4o-mini` | Модель для анализа текста |
| `OPENAI_VISION_MODEL` | `gpt-4o-mini` | Модель для изображений и скриншотов сайтов |
| `API_HOST` | `0.0.0.0` | Хост сервера |
| `API_PORT` | `8000` | Порт сервера |
| `parser_timeout` | `60` | Таймаут загрузки страницы Selenium (сек) |
| `parser_user_agent` | Chrome UA | User-Agent для браузера |
| `history_file` | `history.json` | Файл истории запросов |
| `max_history_items` | `10` | Максимум записей в истории |

Доступные модели ProxyAPI: `gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`, `gpt-3.5-turbo` — см. [документацию ProxyAPI](https://proxyapi.ru/docs/openai-text-generation).

---

## Запуск

### Рекомендуемый способ

```bash
python run.py
```

Скрипт `run.py` запускает uvicorn с `reload=True` — при изменении кода сервер перезагружается автоматически.

### Альтернатива

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### После запуска

| Ресурс | URL |
|--------|-----|
| Веб-интерфейс | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Health check | http://localhost:8000/health |

### Перезапуск после изменений

1. Остановите сервер: **Ctrl+C**
2. Запустите снова: `python run.py`

При `reload=True` перезапуск может произойти сам после сохранения файлов, но для надёжного применения настроек (например, `parser_timeout`) лучше перезапустить вручную.

---

## Использование

### Веб-интерфейс

1. Откройте http://localhost:8000
2. Выберите вкладку в боковом меню:
   - **Анализ текста** — вставьте текст (минимум 10 символов)
   - **Анализ изображений** — загрузите PNG/JPG/GIF/WEBP (drag & drop)
   - **Парсинг сайта** — введите URL (протокол `https://` добавится автоматически)
   - **История** — просмотр и очистка последних запросов

### Пример запроса через curl

**Анализ текста:**

```bash
curl -X POST http://localhost:8000/analyze_text \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Наш конкурент предлагает бесплатную доставку и круглосуточную поддержку...\"}"
```

**Парсинг сайта:**

```bash
curl -X POST http://localhost:8000/parse_demo \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://example.com\"}"
```

---

## Парсинг сайтов (Selenium)

Реализация: `backend/services/parser_service.py`

### Что делает парсер

1. Запускает **headless Chrome** через Selenium
2. Открывает URL (добавляет `https://`, если протокол не указан)
3. Ждёт появление `<body>` и 2 секунды для динамического контента
4. Извлекает:
   - `title` страницы
   - `meta description` (или `og:description`)
   - заголовки **h1, h2, h3**
   - **полный видимый текст** элемента `body` (обрезка до 15 000 символов)
5. Делает **PNG-скриншот** (`driver.get_screenshot_as_png()`)
6. Передаёт скриншот (base64) и весь текст в **Vision API**

### Fallback

Если скриншот не получен, выполняется только текстовый анализ (`analyze_parsed_content`).

### Типичные ошибки парсера

| Сообщение | Причина |
|-----------|---------|
| Превышено время ожидания загрузки страницы | Сайт грузится дольше `parser_timeout` (60 сек) |
| Не удалось найти сайт по указанному адресу | Неверный домен / DNS |
| Соединение отклонено сервером | Сервер недоступен |
| Ошибка браузера | Chrome не установлен или проблема с ChromeDriver |

### Где «лежит» скриншот

Скриншот **не сохраняется в файл**. Его можно увидеть только косвенно:

- в **логах** терминала: `Screenshot: 245.3 KB`
- он отправляется в **ProxyAPI Vision** и не возвращается в JSON-ответе API

Чтобы сохранять скриншоты на диск или показывать в UI — это отдельная доработка (папка `screenshots/`, поле в ответе API и т.д.).

---

## API

### Эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/` | Веб-интерфейс |
| `GET` | `/health` | Проверка работоспособности |
| `POST` | `/analyze_text` | Анализ текста конкурента |
| `POST` | `/analyze_image` | Анализ изображения (multipart) |
| `POST` | `/parse_demo` | Парсинг URL + AI-анализ |
| `GET` | `/history` | Список последних запросов |
| `DELETE` | `/history` | Очистка истории |
| `GET` | `/static/*` | CSS, JS фронтенда |

### POST `/analyze_text`

**Запрос:**

```json
{
  "text": "Текст конкурента для анализа (минимум 10 символов)"
}
```

**Ответ (успех):**

```json
{
  "success": true,
  "analysis": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "unique_offers": ["..."],
    "recommendations": ["..."],
    "summary": "Краткое резюме"
  }
}
```

### POST `/analyze_image`

**Запрос:** `multipart/form-data`, поле `file`

Поддерживаемые типы: `image/jpeg`, `image/png`, `image/gif`, `image/webp`

**Ответ (успех):**

```json
{
  "success": true,
  "analysis": {
    "description": "...",
    "marketing_insights": ["..."],
    "visual_style_score": 7,
    "visual_style_analysis": "...",
    "recommendations": ["..."]
  }
}
```

### POST `/parse_demo`

**Запрос:**

```json
{
  "url": "https://competitor-site.com"
}
```

**Ответ (успех):**

```json
{
  "success": true,
  "data": {
    "url": "https://competitor-site.com",
    "title": "Заголовок страницы",
    "meta_description": "Описание из meta",
    "page_text": "Полный видимый текст страницы...",
    "headings": ["H1: Главный заголовок", "H2: Подзаголовок"],
    "analysis": {
      "strengths": ["..."],
      "weaknesses": ["..."],
      "unique_offers": ["..."],
      "recommendations": ["..."],
      "summary": "..."
    }
  }
}
```

### GET `/history`

```json
{
  "items": [
    {
      "id": "uuid",
      "timestamp": "2026-05-21T12:00:00",
      "request_type": "parse",
      "request_summary": "URL: https://example.com",
      "response_summary": "Краткое резюме ответа..."
    }
  ],
  "total": 1
}
```

Типы `request_type`: `text`, `image`, `parse`.

Подробнее: [docs.md](docs.md), интерактивно — http://localhost:8000/docs

---

## Структура проекта

```
PEm08/
├── backend/
│   ├── main.py                 # FastAPI: маршруты, CORS, статика
│   ├── config.py               # Settings, логирование
│   ├── models/
│   │   └── schemas.py          # Pydantic-модели запросов/ответов
│   └── services/
│       ├── openai_service.py   # ProxyAPI: текст, изображения, сайты
│       ├── parser_service.py   # Selenium Chrome, скриншот, контент
│       └── history_service.py  # history.json
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js                  # Вызовы API, отображение результатов
├── desktop/                    # PyQt6-клиент (опционально)
│   ├── main.py
│   ├── api_client.py
│   └── README.md
├── run.py                      # Точка входа для запуска сервера
├── requirements.txt
├── env.example.txt             # Шаблон .env
├── history.json                # История (создаётся автоматически)
├── README.md                   # Этот файл
└── docs.md                     # Доп. документация API
```

### Слои backend

| Сервис | Файл | Ответственность |
|--------|------|-----------------|
| **API** | `main.py` | HTTP, валидация, оркестрация |
| **OpenAI** | `openai_service.py` | Промпты, вызовы ProxyAPI, парсинг JSON из ответа LLM |
| **Parser** | `parser_service.py` | Selenium, извлечение контента, скриншот |
| **History** | `history_service.py` | CRUD для `history.json` |

---

## Десктопное приложение

В папке `desktop/` — нативное приложение на **PyQt6**, повторяющее веб-функционал.

```bash
# Терминал 1 — backend
python run.py

# Терминал 2 — desktop
cd desktop
pip install -r requirements.txt
python main.py
```

Сборка `.exe`: `python build.py` (см. [desktop/README.md](desktop/README.md)).

> Desktop-приложение подключается к backend на `http://localhost:8000` — сервер должен быть запущен отдельно.

---

## Устранение неполадок

### `PROXY_API_KEY` не задан / ошибки AI

- Проверьте файл `.env` в корне проекта
- Убедитесь, что ключ активен на [proxyapi.ru](https://proxyapi.ru/)
- Перезапустите `python run.py`

### Ошибки Selenium / Chrome

- Установите или обновите **Google Chrome**
- При первом парсинге дождитесь загрузки ChromeDriver (логи `WDM`)
- Увеличьте `parser_timeout` в `backend/config.py` (сейчас **60 сек**)

### Парсинг долгий или падает по таймауту

- Тяжёлые SPA-сайты грузятся дольше — увеличьте `parser_timeout`
- Проверьте доступность URL в обычном браузере

### Порт 8000 занят

```bash
# Windows: найти процесс
netstat -ano | findstr :8000

# Запуск на другом порту (временно)
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

### Логи

При запуске через `run.py` логи пишутся в stdout. Уровни:

- `competitor_monitor.api` — HTTP-запросы
- `competitor_monitor.parser` — Selenium, скриншот
- `competitor_monitor.openai` — вызовы AI

---

## Дополнительная документация

- [docs.md](docs.md) — описание API
- [desktop/README.md](desktop/README.md) — десктопное приложение и сборка exe
- [ProxyAPI — документация](https://proxyapi.ru/docs/openai-text-generation)

---

## Лицензия

MIT License
