# Mini CRM API

Multi-tenant mini-CRM backend service built with FastAPI, SQLAlchemy, and PostgreSQL.

## 🏗️ Architecture

```
app/
├── api/v1/              # HTTP layer
│   ├── endpoints/       # Route handlers
│   │   ├── auth.py
│   │   ├── organizations.py
│   │   ├── contacts.py
│   │   ├── deals.py
│   │   ├── tasks.py
│   │   ├── activities.py
│   │   └── analytics.py
│   ├── dependencies.py  # FastAPI dependencies
│   └── router.py        # Router aggregation
├── services/            # Business logic layer
│   ├── auth.py
│   ├── organization.py
│   ├── contact.py
│   ├── deal.py
│   ├── task.py
│   ├── activity.py
│   └── analytics.py
├── repositories/        # Data access layer
│   ├── base.py
│   ├── user.py
│   ├── organization.py
│   ├── contact.py
│   ├── deal.py
│   ├── task.py
│   └── activity.py
├── models/              # SQLAlchemy ORM models
│   ├── user.py
│   ├── organization.py
│   ├── contact.py
│   ├── deal.py
│   ├── task.py
│   └── activity.py
├── schemas/             # Pydantic schemas
│   ├── auth.py
│   ├── organization.py
│   ├── contact.py
│   ├── deal.py
│   ├── task.py
│   ├── activity.py
│   ├── analytics.py
│   └── base.py
├── core/                # Core functionality
│   ├── config.py        # Settings
│   ├── database.py      # DB connection
│   ├── security.py      # JWT, password hashing
│   ├── exceptions.py    # Custom exceptions
│   └── cache.py         # In-memory caching
└── main.py              # Application entry point
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL 14+
- Docker & Docker Compose (optional)

### Using Docker Compose

```bash
# Start all services
docker-compose up -d

# Run migrations
docker-compose exec app alembic upgrade head

# View logs
docker-compose logs -f app
```

### Manual Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your database credentials

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

### Access

- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## 📚 API Overview

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register user + create organization |
| POST | `/api/v1/auth/login` | Get access & refresh tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |

### Organizations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/organizations/me` | List user's organizations |
| POST | `/api/v1/organizations` | Create organization |
| GET | `/api/v1/organizations/{id}/members` | List members |
| POST | `/api/v1/organizations/{id}/members` | Add member |
| PATCH | `/api/v1/organizations/{id}/members/{member_id}` | Update role |
| DELETE | `/api/v1/organizations/{id}/members/{member_id}` | Remove member |

### Contacts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/contacts` | List contacts (paginated) |
| POST | `/api/v1/contacts` | Create contact |
| GET | `/api/v1/contacts/{id}` | Get contact |
| PATCH | `/api/v1/contacts/{id}` | Update contact |
| DELETE | `/api/v1/contacts/{id}` | Delete contact |

### Deals

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/deals` | List deals (with filters) |
| POST | `/api/v1/deals` | Create deal |
| GET | `/api/v1/deals/{id}` | Get deal |
| PATCH | `/api/v1/deals/{id}` | Update deal |
| DELETE | `/api/v1/deals/{id}` | Delete deal |

### Tasks

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/tasks` | List tasks |
| POST | `/api/v1/tasks` | Create task |
| GET | `/api/v1/tasks/{id}` | Get task |
| PATCH | `/api/v1/tasks/{id}` | Update task |
| DELETE | `/api/v1/tasks/{id}` | Delete task |

### Activities

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/deals/{deal_id}/activities` | Get deal timeline |
| POST | `/api/v1/deals/{deal_id}/activities` | Add comment |

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/deals/summary` | Deals summary by status |
| GET | `/api/v1/analytics/deals/funnel` | Sales funnel |

## 🔐 Authentication

### Headers

```http
Authorization: Bearer <access_token>
X-Organization-Id: <organization_id>
```

### Roles

| Role | Permissions |
|------|-------------|
| **owner** | Full access, manage organization |
| **admin** | Full access, manage organization |
| **manager** | Full access except org settings |
| **member** | View all, modify own resources only |

## 📊 Data Models

### Deal Statuses
- `new` - New deal
- `in_progress` - In progress
- `won` - Won (requires amount > 0)
- `lost` - Lost

### Deal Stages (Pipeline)
1. `qualification` - Initial qualification
2. `proposal` - Proposal sent
3. `negotiation` - In negotiation
4. `closed` - Deal closed

### Activity Types
- `comment` - User comment (manual)
- `status_changed` - Status change (auto)
- `stage_changed` - Stage change (auto)
- `task_created` - Task created (auto)
- `system` - System events

## ⚠️ Business Rules

1. **Won deals require positive amount**: Cannot mark deal as `won` if `amount <= 0`
2. **Contact deletion blocked**: Cannot delete contact with associated deals
3. **Member restrictions**: Members can only modify their own resources
4. **Due date validation**: Task due_date must be today or future
5. **Stage rollback**: Only admin/owner can move stage backward
6. **Organization isolation**: Resources must belong to same organization

## 🧪 Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# Verbose output
pytest -v -s
```

## 📁 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `SECRET_KEY` | JWT signing key | Required |
| `DEBUG` | Enable debug mode | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `CACHE_TTL_SECONDS` | Analytics cache TTL | `60` |

## 📝 Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Amount must be greater than 0 for won deals",
    "details": {
      "field": "amount",
      "rule": "won_deal_amount"
    }
  }
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Request validation failed |
| `BUSINESS_RULE_VIOLATION` | 400 | Business rule violated |
| `AUTHENTICATION_ERROR` | 401 | Invalid/missing credentials |
| `FORBIDDEN` | 403 | Access denied |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Resource conflict |
| `INTERNAL_ERROR` | 500 | Server error |

## 🛠️ Development

### Code Style

```bash
# Format code
ruff format .

# Lint
ruff check .

# Type checking
mypy app/
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

## 📄 License

MIT License
