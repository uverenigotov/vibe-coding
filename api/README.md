# Vibe Coding — Telegram form API

Отдельный backend для формы обратной связи сайта. Сервис отправляет заявки от имени `@amcp_a7cf04d2_bot` в группу с ID `-1001165399758`. Токен хранится только в переменных окружения Render.

## Render Web Service

Создайте отдельный **Web Service** из репозитория `uverenigotov/vibe-coding`:

- Branch: `main` (после объединения этого PR)
- Root Directory: `api`
- Runtime: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

## Environment Variables

Задайте в Render → Environment:

- `TELEGRAM_BOT_TOKEN` — токен бота AI MEDIA PRO из BotFather. Не публикуйте его и не отправляйте в переписке.
- `TELEGRAM_CHAT_ID` — `-1001165399758`
- `ALLOWED_ORIGINS` — `https://uverenigotov.github.io`

Сохраните переменные и выполните Deploy. Проверка доступности: `https://<имя-сервиса>.onrender.com/health` должна вернуть JSON с `"ok": true`.

## Endpoint

`POST /api/contact`, JSON:

```json
{
  "name": "Имя",
  "topic": "Тема обращения",
  "message": "Текст вопроса",
  "website": ""
}
```

Успешный ответ возвращается только после подтверждения Telegram Bot API. Есть ограничения длины полей, honeypot и базовый лимит частоты запросов. Входные данные отправляются как обычный текст.

Форма сайта подключается к этому endpoint отдельным изменением после того, как Render выдаст постоянный URL сервиса. До этого текущая форма продолжает работать по старому сценарию и не заявляет об автоматической отправке.
