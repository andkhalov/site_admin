# Admin Agent

Telegram-бот для управления веб-проектом через чат. Позволяет нетехническому пользователю вносить изменения в сайт, получать отчёты, откатывать правки и деплоить — всё через Telegram.

Агент принимает запросы на естественном языке, формирует план, запрашивает подтверждение и выполняет задачи через [Claude Code](https://docs.anthropic.com/en/docs/claude-code) на хосте.

## Как это работает

```
Пользователь (Telegram)
        │
        ▼
┌─────────────────┐
│  Admin Agent     │  ← демон-процесс (Python)
│  (Telegram Bot)  │
└────────┬────────┘
         │  subprocess
         ▼
┌─────────────────┐
│  Claude Code     │  ← AI-исполнитель на хосте
│  (CLI)           │
└────────┬────────┘
         │  git, файлы, docker
         ▼
┌─────────────────┐
│  Обслуживаемый   │  ← любой проект
│  проект (сайт)   │
└─────────────────┘
```

Агент универсален — он не содержит бизнес-логики конкретного сайта. Управляемый проект задаётся через переменные окружения.

## Возможности

- **Изменение сайта** — контент, стили, логика. Агент создаёт checkpoint-коммит, выполняет изменения, тестирует и ждёт подтверждения. При отказе — автоматический откат.
- **Отчёты** — анализ структуры проекта, состояния git, доступности сайта.
- **Приём файлов** — загрузка файлов и фото через Telegram, автоматический анализ содержимого, сохранение в проект.
- **Откат** — выбор коммита из истории и возврат к нему с двойным подтверждением.
- **Деплой** — сбор статики, перезапуск сервиса, проверка доступности.
- **Дневник** — автоматический журнал всех операций с хэшами коммитов.

## Безопасность

- Перед любым изменением — план и подтверждение пользователя
- Checkpoint-коммит до каждого изменения
- Автоматическое тестирование после изменений (`manage.py check`, HTTP-проверка)
- Возможность отката в один клик
- Авторизация через пароль
- Деструктивные действия требуют двойного подтверждения

## Установка

### Требования

- Python 3.11+
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) установлен и доступен на хосте
- Telegram-бот, созданный через [@BotFather](https://t.me/BotFather)
- Git-репозиторий обслуживаемого проекта

### Шаги

```bash
git clone https://github.com/andkhalov/site_admin.git
cd site_admin

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Заполните .env реальными значениями (см. ниже)

python bot.py
```

### Настройка .env

```env
# Telegram Bot
TG_BOT_KEY=токен_от_botfather
TG_BOT_NAME=@имя_бота
BOT_PASS=пароль_для_авторизации

# Пути к обслуживаемому проекту
PROJ_FOLDER=/path/to/project/root
SITE_FOLDER=/path/to/site/app
SITE_URL=https://your-site.com/

# Опционально
CLAUDE_CLI_PATH=claude
GUNICORN_SERVICE=your-gunicorn-service
```

| Переменная | Описание |
|---|---|
| `TG_BOT_KEY` | Токен Telegram-бота от BotFather |
| `TG_BOT_NAME` | Имя бота в Telegram |
| `BOT_PASS` | Пароль для авторизации пользователей |
| `SITE_FOLDER` | Путь к приложению (Django app) |
| `PROJ_FOLDER` | Путь к корню проекта (git-репозиторий) |
| `SITE_URL` | URL сайта для проверки доступности |
| `CLAUDE_CLI_PATH` | Путь к Claude Code CLI (по умолчанию `claude`) |
| `GUNICORN_SERVICE` | Имя systemd-сервиса gunicorn для деплоя |

## Запуск как systemd-сервис

```bash
sudo cp admin-agent.service /etc/systemd/system/
# Отредактируйте пути в admin-agent.service под вашу систему
sudo systemctl daemon-reload
sudo systemctl enable admin-agent
sudo systemctl start admin-agent
```

## Команды бота

| Команда | Описание |
|---|---|
| `/start` | Начало работы, авторизация |
| `/status` | Git-статус проекта и доступность сайта |
| `/report` | Подробный AI-анализ проекта |
| `/rollback` | Откат к выбранному коммиту |
| `/deploy` | Сбор статики + перезапуск сервиса |
| `/diary` | Последние записи из журнала операций |
| `/help` | Справка по командам |

Любое текстовое сообщение обрабатывается как запрос на изменение.

## Структура проекта

```
├── bot.py                  # Точка входа — Telegram-бот
├── handlers/               # Обработчики команд
│   ├── auth.py             # Авторизация по паролю
│   ├── changes.py          # Изменения сайта (основной workflow)
│   ├── reports.py          # Отчёты и статус
│   ├── files.py            # Приём файлов
│   └── rollback.py         # Откат изменений
├── services/               # Сервисный слой
│   ├── claude_runner.py    # Запуск Claude Code CLI
│   ├── git_ops.py          # Git-операции
│   ├── deploy.py           # Деплой (collectstatic + gunicorn)
│   ├── diary.py            # Журнал операций
│   └── testing.py          # Тестирование после изменений
├── utils/                  # Утилиты
│   ├── config.py           # Загрузка .env
│   └── messaging.py        # Форматирование сообщений Telegram
├── tests/                  # Тесты
├── admin-agent.service     # Systemd unit-файл
├── requirements.txt        # Зависимости
├── .env.example            # Шаблон конфигурации
└── LICENSE                 # MIT License
```

## Стек

- Python 3.11+
- [python-telegram-bot](https://python-telegram-bot.org/) — Telegram API
- [python-dotenv](https://github.com/theskumar/python-dotenv) — конфигурация
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) — AI-исполнитель (subprocess)
- Git, Docker — управление проектом и деплой

## Лицензия

[MIT](LICENSE)
