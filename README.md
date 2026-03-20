# Telegram Shop MVP

Компактный MVP: Django (admin + API), Aiogram 3 бот, Next.js webapp, PostgreSQL, Docker.

## Быстрый старт

1. Скопируйте окружение: `copy .env.example .env` (Windows) или `cp .env.example .env`
2. Укажите в `.env`: `BOT_TOKEN`, `API_BASE_URL=http://admin:8000/api`. Для тестов без реальной подписки на канал из seed: `SUBSCRIPTION_CHECK=false`.
3. Запуск: `docker compose up --build`
4. Демо-данные в БД (один раз, идемпотентно):

   ```bash
   docker compose exec admin python manage.py seed_data
   ```

5. Откройте в браузере:
   - Django admin: <http://localhost:8000/admin/>
   - WebApp: <http://localhost:3000>

## Что проверить в Telegram (чеклист)

Используйте бота с **`BOT_TOKEN` из `.env`**, с которым поднят сервис `bot` (`docker compose up`).

1. **`/start`** — регистрация, при необходимости номер телефона и подписка на каналы из seed.
2. **`/catalog`** — корневые категории; подкатегории или список товаров; пагинация; карточка товара; **Add to cart**.
3. **`/cart`** — когда в корзине есть товары: строки с ➕/➖/❌, **Clear cart**, кнопка **Checkout** (при пустой корзине кнопки Checkout нет — сначала добавьте товар из `/catalog`).
4. **Checkout** — ввод имени → ввод телефона → сообщение **Order created** / **Order ID: …**
5. Снова **`/cart`** — **пусто** (корзина очищена бэкендом при создании заказа).

### Уведомление админу о заказе

1. В боте отправь **`/id`** — придёт твой числовой Telegram ID.
2. В Django admin: **Bot settings** → поле **`admin_chat_id`** → вставь это число → сохрани.
3. Напиши боту **`/start`** с этого аккаунта (иначе бот не сможет слать тебе личные сообщения).
4. После успешного checkout админ получит текст вида `New order #…`, позиции и total.

### Inline FAQ (любой чат)

1. В [@BotFather](https://t.me/BotFather) для бота включи **Inline mode**: `/setinline` → выбери бота → **Enable** → placeholder, например `Search FAQ`.
2. В **любом чате** в поле ввода (где пишешь сообщение) набери `@username_твоего_бота`, **пробел**, затем запрос (например `order` или `delivery`).
3. **Не нажимай «Отправить» / Enter.** Подождите панель **над клавиатурой** со списком результатов и **тапни по пункту** — так вставляется ответ FAQ. Если ты отправил строку как обычное сообщение в чат, inline-меню **не появится** — это ожидаемое поведение Telegram.

### Рассылки (broadcasts)

1. В Django admin создай **Broadcast**: заголовок и текст; статус выставь **Ready** (в очередь попадают только **Ready**, не **Draft**).
2. У клиентов в БД должен быть `telegram_id` (обычно после **`/start`** и регистрации). Заблокированные (`is_blocked`) в список рассылки не попадают.
3. С аккаунта, чей Telegram ID совпадает с **`admin_chat_id`**, в боте выполни **`/send_broadcasts`** — бот заберёт pending-рассылки из API, отправит текст всем клиентам (ошибки по отдельным чатам пропускает), пометит рассылку как **Sent**.

API (для отладки): `GET /api/customers/`, `GET /api/broadcasts/pending/`, `POST /api/broadcasts/<id>/mark-sent/`.

Если **`admin_chat_id` пусто** — уведомление не шлётся; ошибка отправки **не отменяет** заказ (смотри логи контейнера `bot`).

Если **`/catalog`** отвечает «Catalog is empty» — в БД нет категорий: выполните `seed_data` (см. выше) или добавьте данные через Django admin.

## Сервисы

| Сервис | Роль |
|--------|------|
| `admin` | Django, ORM, admin, REST API |
| `bot` | Aiogram 3, только HTTP к API |
| `webapp` | Next.js (заглушка / дальнейшая доработка) |
| `db` | PostgreSQL |
