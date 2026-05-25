# 🚀 Инструкция запуска портала VERA-Rent

## Быстрый запуск (одной командой)

Дважды кликните на файл **`start_portal.bat`** в корне проекта.
Он автоматически запустит все 3 сервиса.

---

## Пошаговый запуск вручную

### Шаг 1: Запуск Backend (Flask API)

Откройте **Терминал 1** в VS Code и выполните:

```bash
cd "e:\Портал\Портал сдача в аренду строительнойтехники"
python app.py
```

Ожидаемый вывод:
```
Starting VERA-Rent Portal v1.0.0...
Listening on 0.0.0.0:5000
 * Running on http://127.0.0.1:5000
```

### Шаг 2: Запуск Frontend (Vite Dev Server)

Откройте **Терминал 2** и выполните:

```bash
cd "e:\Портал\Портал сдача в аренду строительнойтехники\frontend"
npm run dev
```

Ожидаемый вывод:
```
  ➜  Local:   http://localhost:3000/
  ➜  Network: http://192.168.18.43:3000/
```

### Шаг 3: Запуск Cloudflare Tunnel (глобальный доступ)

Откройте **Терминал 3** и выполните:

```bash
cd "e:\Портал\Портал сдача в аренду строительнойтехники"
.\cloudflared.exe tunnel --url http://localhost:3000
```

Через 5-10 секунд в выводе появится строка:
```
INF | https://xxxxx-xxxxx-xxxxx.trycloudflare.com |
```

**Это и есть ваша глобальная ссылка!** Скопируйте её и отправьте другим пользователям.

> ⚠️ **Важно:** URL меняется при каждом перезапуске cloudflared (это бесплатный quick tunnel).

### Альтернативный способ получить URL туннеля

Если вывод cloudflared в интерактивном режиме и URL не виден, выполните в отдельном терминале:

```powershell
powershell -Command "Start-Process -FilePath '.\cloudflared.exe' -ArgumentList 'tunnel','--url','http://localhost:3000' -RedirectStandardError 'cf_tunnel_new.log' -NoNewWindow -PassThru | Out-Null; Start-Sleep -Seconds 15; Get-Content 'cf_tunnel_new.log' | Select-String 'trycloudflare'"
```

---

## Доступ к порталу

| Тип доступа | URL |
|---|---|
| Локально (ваш ПК) | http://localhost:3000 |
| Локальная сеть (LAN) | http://192.168.18.43:3000 |
| Глобальный (интернет) | https://xxxxx.trycloudflare.com (см. вывод cloudflared) |

---

## Остановка сервисов

Для остановки всех сервисов выполните:

```powershell
powershell -Command "Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force; Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force; Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force; Write-Host 'Все сервисы остановлены'"
```

Или просто закройте все окна терминалов.

---

## Структура сервисов

```
┌─────────────────────────────────────────────────┐
│  Cloudflare Tunnel (cloudflared.exe)            │
│  https://xxxxx.trycloudflare.com ──────────┐    │
│                                             │    │
│  ┌──────────────────────────────────────┐   │    │
│  │  Vite Dev Server (порт 3000)        │◄──┘    │
│  │  - Отдаёт Vue.js SPA               │        │
│  │  - Проксирует /api → Flask          │        │
│  │                                      │        │
│  │  ┌──────────────────────────────┐   │        │
│  │  │  Flask Backend (порт 5000)   │   │        │
│  │  │  - REST API                  │   │        │
│  │  │  - Хранение данных (JSON)    │   │        │
│  │  │  - Обработка изображений     │   │        │
│  │  └──────────────────────────────┘   │        │
│  └──────────────────────────────────────┘        │
└─────────────────────────────────────────────────┘
```

---

## Страницы портала

| Страница | URL | Описание |
|---|---|---|
| Главная | `/` | Hero, категории, популярная техника |
| Витрина | `/showcase` | Каталог с фильтрами и сортировкой |
| Карточка техники | `/showcase/:id` | Галерея, характеристики, зум |
| Добавить технику | `/showcase/add` | Мастер (wizard) 4 шага |
| Редактировать | `/showcase/:id/edit` | Редактирование карточки |
| Фото-менеджер | `/showcase/:id/photos` | Загрузка/удаление фото |
| Сравнение | `/showcase/compare` | Сравнение до 4 единиц |
| Каталог (старый) | `/equipment` | Базовый каталог |
| Заказы | `/orders` | Список заказов |
| Профиль | `/profile` | Рейтинг, настройки |
| Дашборд | `/dashboard` | Статистика |
| Чат-бот | `/chat` | ИИ-ассистент |

---

## Тестовые пользователи

Создаются автоматически при запуске `seed_showcase.py` (включён в `start_portal.bat`):

| Email | Пароль | Роль |
|---|---|---|
| admin@vera-rent.com | admin123 | Арендодатель (admin) |
| owner@vera-rent.com | owner123 | Арендодатель |
| renter@vera-rent.com | renter123 | Арендатор |

> ⚠️ **Важно:** IRIS хранит данные в shared memory. После перезагрузки компьютера данные могут быть потеряны. Скрипт `seed_showcase.py` автоматически пересоздаёт пользователей и технику.

---

## Требования

- **Python 3.10+** с пакетами из `requirements.txt`
- **Node.js 18+** с npm
- **cloudflared.exe** (уже скачан в корне проекта)
