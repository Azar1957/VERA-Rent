# VERA-Rent Portal

IRIS-based marketplace for construction equipment rental with multi-factor renter rating system.

## Architecture

- **Backend**: Python / Flask REST API
- **Database**: InterSystems IRIS (globals-based storage)
- **Auth**: JWT tokens (PyJWT)

## Project Files

| File | Description |
|------|-------------|
| `app.py` | Flask application factory & entry point |
| `config.py` | Configuration from environment variables |
| `db.py` | IRIS connection & globals helper layer |
| `models.py` | Data-access layer (User, Equipment, RentalOrder, Reputation) |
| `auth.py` | JWT token generation & route decorators |
| `routes_auth.py` | `/api/auth/*` – register, login, profile |
| `routes_equipment.py` | `/api/equipment/*` – CRUD & search |
| `routes_orders.py` | `/api/orders/*` – booking lifecycle |
| `routes_rating.py` | `/api/rating/*` – reputation queries |

## API Endpoints

### Auth
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/auth/register` | – | Register (email, password, role) |
| POST | `/api/auth/login` | – | Login → JWT token |
| GET | `/api/auth/me` | Bearer | Current user profile |

### Equipment
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/equipment` | – | Search/list (filters: type, location, max_daily_rate) |
| GET | `/api/equipment/:id` | – | Equipment detail |
| POST | `/api/equipment` | Owner | Create equipment listing |
| PUT | `/api/equipment/:id` | Owner | Update listing |
| DELETE | `/api/equipment/:id` | Owner | Delete listing |

### Orders
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/orders` | Renter | Book equipment |
| GET | `/api/orders` | Bearer | List my orders |
| GET | `/api/orders/:id` | Bearer | Order detail |
| POST | `/api/orders/:id/confirm` | Owner | Confirm/reject booking |
| POST | `/api/orders/:id/activate` | Owner | Mark equipment handed over |
| POST | `/api/orders/:id/return` | Renter | Signal return |
| POST | `/api/orders/:id/complete` | Owner | Complete & rate renter |

### Rating
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/rating/:user_id` | – | Get user reputation |
| GET | `/api/rating/me` | Bearer | My reputation |
| POST | `/api/rating/:user_id/recalculate` | Admin | Force recalculation |

### System
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Service info |
| GET | `/health` | Health check + IRIS connectivity |

## Rating System

Three-factor weighted score (0–100):
- **Accuracy (40%)** – equipment handling quality
- **Financial (30%)** – payment discipline
- **Performance (30%)** – contract compliance

`FinalScore = BaseScore × ReliabilityCoefficient`

Reliability ramps from 0.5→1.0 over first 50 rentals. Sliding window of last 500 rentals.

## Quick Start

```bash
cp .env.example .env
pip install -r requirements.txt
python app.py
```

## Docker

```bash
docker-compose up --build
```

## License

Proprietary – VER Portal
