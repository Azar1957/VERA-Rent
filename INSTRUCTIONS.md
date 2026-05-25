# Инструкция по дальнейшей работе с проектом VERA-Rent

## Текущее состояние

Реализован MVP REST API со следующим функционалом:
- ✅ Регистрация и авторизация (JWT)
- ✅ CRUD техники с фильтрацией
- ✅ Полный жизненный цикл заказа (бронирование → подтверждение → активация → возврат → завершение)
- ✅ Трёхфакторная рейтинговая система
- ✅ Хранение данных в глобалях IRIS
- ✅ Health-check с проверкой IRIS

## Следующие шаги по этапам ТЗ

### Этап 1 – Доработка MVP

| Задача | Приоритет | Описание |
|--------|-----------|----------|
| 2FA (TOTP) | Высокий | Добавить генерацию TOTP-секрета при регистрации и проверку кода при входе (библиотека `pyotp`) |
| KYC/KYB интеграция | Высокий | Интеграция с европейскими сервисами верификации (API Onfido, Sumsub или аналог) |
| eIDAS подпись | Высокий | Интеграция с QTSP (Signicat/Dokobit) для подписания договоров |
| Escrow-платежи | Высокий | Интеграция с LiquidTrust или Adyen для блокировки средств |
| SEPA-платежи | Средний | Мультивалютность (EUR, GBP, CHF) через платёжный шлюз |
| Загрузка фото | Средний | Эндпоинт для загрузки фото техники (хранение в IRIS BLOB или S3) |
| Валидация данных | Средний | Добавить Pydantic или marshmallow для валидации входных данных |
| Тесты | Средний | Unit-тесты и интеграционные тесты (pytest) |

### Этап 2 – ИИ и IoT

| Задача | Приоритет | Описание |
|--------|-----------|----------|
| Компьютерное зрение | Высокий | Модуль сравнения фото техники до/после (PyTorch/ONNX) для автоматического определения повреждений |
| AutoML скоринг | Высокий | Предиктивная модель для динамического расчёта страхового депозита на основе встроенного AutoML IRIS |
| GPS/IoT интеграция | Средний | Подключение к API RecovR/TrackUnit для геозонирования и телеметрии |
| Глобаль `^EquipmentDamage` | Средний | Хранение результатов осмотра (тип повреждения, степень, локализация) |

### Этап 3 – GenAI и масштабирование

| Задача | Приоритет | Описание |
|--------|-----------|----------|
| RAG чат-бот | Средний | Векторизация описаний техники (IRIS EMBEDDING), поиск по характеристикам |
| Генерация договоров | Средний | LLM-генерация черновиков с последующей подписью через eIDAS |
| Локализация | Средний | Мультиязычность (DE, FR, NL, EN) |
| ECP масштабирование | Низкий | Горизонтальное масштабирование на несколько нод IRIS |

## Как добавлять новые эндпоинты

1. Создайте файл `routes_<модуль>.py` с `Blueprint`
2. Зарегистрируйте blueprint в `app.py` → `create_app()`
3. Используйте декораторы из `auth.py`:
   - `@login_required` – любой авторизованный пользователь
   - `@role_required("owner")` – только владельцы
   - `@role_required("renter")` – только арендаторы
   - `@role_required("admin")` – только администраторы

## Как работать с глобалями IRIS

```python
from db import gset, gget, giter, next_id

# Создать запись
uid = next_id("MyGlobal")
gset("MyGlobal", (str(uid),), json.dumps(data))

# Прочитать
raw = gget("MyGlobal", (str(uid),))
data = json.loads(raw)

# Перебрать все записи
for key in giter("MyGlobal"):
    ...
```

## Запуск в режиме разработки

Проект состоит из двух частей: **Backend** (Flask API) и **Frontend** (Vue.js + Vite).

### Предварительные требования

- Python 3.10+
- Node.js 18+
- InterSystems IRIS (запущен на localhost:1972)

### Шаг 1 — Настройка окружения

```bash
# Создайте .env из примера
cp .env.example .env
# Отредактируйте .env при необходимости (ключи JWT, параметры IRIS и т.д.)
```

### Шаг 2 — Установка зависимостей

```bash
# Backend
pip install -r requirements.txt

# Frontend
cd frontend && npm install
```

### Шаг 3 — Запуск Backend (Flask API)

```bash
# Из корня проекта:
python app.py
# Сервер будет доступен на http://localhost:5000
```

### Шаг 4 — Запуск Frontend (Vue.js dev-сервер)

```bash
# Из папки frontend:
cd frontend
npm run dev
# Сервер будет доступен на http://localhost:5173
```

### Быстрый запуск (две команды в отдельных терминалах)

**Терминал 1 — Backend:**
```bash
python app.py
```

**Терминал 2 — Frontend:**
```bash
cd frontend && npm run dev
```

### Docker (альтернативный способ)

```bash
docker-compose up --build
```

## Тестирование API (примеры curl)

```bash
# Регистрация владельца
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@test.com","password":"pass123","role":"owner","company":"BuildCo"}'

# Вход
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"owner@test.com","password":"pass123"}'

# Создание техники (подставьте свой токен)
curl -X POST http://localhost:5000/api/equipment \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"title":"Экскаватор Kubota U55","type":"excavator","daily_rate":450,"location":"Berlin"}'

# Поиск техники
curl http://localhost:5000/api/equipment?type=excavator&location=Berlin

# Бронирование (от имени арендатора)
curl -X POST http://localhost:5000/api/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <RENTER_TOKEN>" \
  -d '{"equipment_id":1,"start_date":"2026-06-01","end_date":"2026-06-05","total_price":2250}'
```

## Структура глобалей в IRIS

```
^User(id)                    = JSON профиля
^UserIdx(email)              = id (индекс для поиска по email)
^Equipment(id)               = JSON карточки техники
^RentalOrder(id)             = JSON заказа
^RentHistory(user_id, date)  = order_id
^Reputation(user_id)         = JSON {acc, fin, perf, final_score, num_rentals}
```

## Контакты и ресурсы

- [InterSystems IRIS Documentation](https://docs.intersystems.com/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [PyJWT](https://pyjwt.readthedocs.io/)
