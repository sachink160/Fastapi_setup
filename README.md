# FastAPI Application

A comprehensive FastAPI application with authentication, file management, payments, notifications, and AI capabilities.

## Features

- **Authentication & Authorization**: JWT-based auth with email verification
- **User Management**: Complete user CRUD operations with profiles
- **File Management**: Upload, download, and manage files with thumbnails
- **Payment Integration**: Stripe integration for subscriptions
- **Notifications**: Email and SMS notifications via Twilio
- **Background Tasks**: APScheduler and Celery for async tasks
- **AI Integration**: Optional AI agents with RAG and chatbot capabilities
- **Caching**: Redis-based caching for improved performance
- **Database**: PostgreSQL with SQLAlchemy ORM
- **API Documentation**: Auto-generated OpenAPI/Swagger docs
- **Docker Support**: Complete Docker setup with docker-compose
- **Production Ready**: Nginx reverse proxy with SSL support

## Project Structure

```
project_name/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI entrypoint
│   ├── config.py                # Configurations (env, settings)
│   ├── database.py              # DB session, connection pool
│   ├── logger.py                # Centralized logging
│   ├── utils/                   # Utility functions
│   │   ├── __init__.py
│   │   ├── security.py          # JWT, password hashing, OAuth
│   │   ├── email.py             # Email notifications
│   │   ├── cache.py             # Redis cache utils
│   │   ├── pagination.py        # Pagination helpers
│   │   └── common.py            # Common reusable functions
│   │
│   ├── core/                    # Core business logic
│   │   ├── __init__.py
│   │   ├── auth.py              # Authentication service
│   │   ├── subscription.py      # Subscription/payment logic
│   │   ├── file_service.py      # File management
│   │   └── notification.py      # Twilio/Email/Push notifications
│   │
│   ├── models/                  # Database models
│   │   ├── __init__.py
│   │   └── user.py              # Example user model
│   │
│   ├── schemas/                 # Pydantic schemas
│   │   ├── __init__.py
│   │   └── user_schema.py       # User schemas
│   │
│   ├── routes/                  # Routers (API endpoints)
│   │   ├── __init__.py
│   │   ├── user_routes.py       # User management
│   │   ├── auth_routes.py       # Login, register, refresh
│   │   ├── subscription_routes.py # Payment/subscription APIs
│   │   ├── file_routes.py       # File upload/download
│   │   └── health_routes.py     # Health check, status
│   │
│   ├── workers/                 # Background tasks
│   │   ├── __init__.py
│   │   ├── scheduler.py         # APScheduler jobs
│   │   └── tasks.py             # Celery/RQ tasks
│   │
│   ├── ai_agents/ (optional)    # For AI projects only
│   │   ├── __init__.py
│   │   ├── rag.py
│   │   ├── chatbot.py
│   │   └── tools.py
│   │
│   └── migrations/              # Alembic migrations
│
├── storage/                     # File storage
├── logs/                        # Log files
├── tests/                       # Unit & integration tests
│
├── requirements.txt             # Production deps
├── requirements-dev.txt         # Dev deps
├── .env.example                 # Env template
├── .gitignore
│
├── Dockerfile
├── docker-compose.yml
├── nginx.conf
│
├── README.md
└── Makefile                     # For common commands
```

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd fastapi-app
make setup
```

### 2. Configure Environment

Edit `.env` file with your configuration:

```bash
# Database
DATABASE_URL="postgresql://username:password@localhost:5432/fastapi_db"

# Redis
REDIS_URL="redis://localhost:6379"

# JWT
JWT_SECRET_KEY="your-secret-key-here"

# Email (optional)
SMTP_HOST="smtp.gmail.com"
SMTP_USERNAME="your-email@gmail.com"
SMTP_PASSWORD="your-app-password"

# Stripe (optional)
STRIPE_SECRET_KEY="sk_test_..."

# Twilio (optional)
TWILIO_ACCOUNT_SID="AC..."
TWILIO_AUTH_TOKEN="..."
```

### 3. Setup Database

```bash
# Start PostgreSQL and Redis
docker-compose up -d db redis

# Run migrations
make migrate
```

### 4. Run Application

```bash
# Development
make run

# Production
make run-prod
```

### 5. Access Application

- API: http://localhost:8000
- Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/v1/health

## Docker Setup

### Development

```bash
# Start all services
make docker-up

# View logs
make docker-logs

# Stop services
make docker-down
```

### Production

```bash
# Build and run
make docker-build
docker-compose -f docker-compose.prod.yml up -d
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout user
- `POST /api/v1/auth/request-password-reset` - Request password reset
- `POST /api/v1/auth/reset-password` - Reset password
- `POST /api/v1/auth/verify-email` - Verify email address

### Users
- `GET /api/v1/users/me` - Get current user profile
- `PUT /api/v1/users/me` - Update current user profile
- `POST /api/v1/users/me/api-key` - Generate API key
- `DELETE /api/v1/users/me/api-key` - Revoke API key

### Files
- `POST /api/v1/files/upload` - Upload file
- `GET /api/v1/files/download/{file_path}` - Download file
- `DELETE /api/v1/files/{file_path}` - Delete file
- `GET /api/v1/files/list` - List user files
- `GET /api/v1/files/storage/usage` - Get storage usage

### Subscriptions
- `POST /api/v1/subscriptions/create` - Create subscription
- `GET /api/v1/subscriptions/status` - Get subscription status
- `POST /api/v1/subscriptions/cancel` - Cancel subscription
- `GET /api/v1/subscriptions/payment-methods` - Get payment methods

### Health
- `GET /api/v1/health` - Basic health check
- `GET /api/v1/health/detailed` - Detailed health check
- `GET /api/v1/status` - Service status

## Development

### Code Quality

```bash
# Format code
make format

# Run linting
make lint

# Run tests
make test
```

### Database Migrations

```bash
# Create migration
make migrate-create message="Add new table"

# Apply migrations
make migrate

# Rollback migration
make migrate-downgrade
```

### Background Tasks

The application supports both APScheduler and Celery for background tasks:

- **APScheduler**: Built-in scheduler for simple tasks
- **Celery**: Distributed task queue for complex workflows

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PROJECT_NAME` | Application name | "FastAPI Application" |
| `DEBUG` | Debug mode | `false` |
| `SECRET_KEY` | Secret key for JWT | Required |
| `DATABASE_URL` | Database connection string | Required |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `JWT_SECRET_KEY` | JWT signing key | Required |
| `SMTP_HOST` | SMTP server host | Optional |
| `STRIPE_SECRET_KEY` | Stripe secret key | Optional |
| `TWILIO_ACCOUNT_SID` | Twilio account SID | Optional |

### Database Configuration

The application uses PostgreSQL with SQLAlchemy ORM. Connection pooling is configured for optimal performance.

### Redis Configuration

Redis is used for caching and session storage. Configure connection parameters in the environment variables.

## Security

- JWT-based authentication with refresh tokens
- Password hashing using bcrypt
- CORS protection
- Rate limiting via Nginx
- Input validation with Pydantic
- SQL injection protection with SQLAlchemy ORM

## Monitoring

- Health check endpoints
- Structured logging
- Error tracking
- Performance metrics

## Deployment

### Production Checklist

1. Set `DEBUG=false`
2. Configure production database
3. Set up Redis cluster
4. Configure email service
5. Set up payment processing
6. Configure SSL certificates
7. Set up monitoring
8. Configure backups

### Scaling

- Use multiple worker processes
- Implement database read replicas
- Use Redis cluster for caching
- Implement CDN for static files
- Use load balancer for multiple instances

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run quality checks
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue on GitHub
- Check the documentation
- Review the API docs at `/docs`

## Changelog

### v1.0.0
- Initial release
- Complete authentication system
- File management
- Payment integration
- Notification system
- AI agents (optional)
- Docker support
- Production-ready configuration
