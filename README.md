# E-commerce Backend API

A complete, production-ready FastAPI backend application for an e-commerce platform with inventory management, payment processing, and order tracking.

## Features

- **User Management**: Registration, authentication, and authorization with JWT tokens
- **Product Management**: CRUD operations for products with inventory tracking
- **Order Management**: Order creation, tracking, and status updates
- **Inventory Management**: Real-time inventory tracking with low-stock alerts
- **Payment Processing**: Payment creation and status tracking
- **Role-Based Access Control**: Admin and user roles with different permissions
- **RESTful API**: Clean, well-documented API endpoints
- **Database Migrations**: Alembic for database schema management
- **Comprehensive Testing**: Unit and integration tests with pytest
- **Docker Support**: Containerized deployment with Docker Compose

## Tech Stack

- **Framework**: FastAPI 0.104.1
- **Database**: PostgreSQL with SQLAlchemy (async)
- **Caching**: Redis
- **Authentication**: JWT (JSON Web Tokens)
- **Migrations**: Alembic
- **Testing**: Pytest with async support
- **Validation**: Pydantic v2
- **ASGI Server**: Uvicorn

## Project Structure

```
.
├── app/
│   ├── api/
│   │   ├── deps.py              # API dependencies
│   │   └── routes/
│   │       └── v1/              # API version 1 routes
│   │           ├── auth.py      # Authentication endpoints
│   │           ├── users.py     # User management
│   │           ├── products.py  # Product management
│   │           ├── orders.py    # Order management
│   │           ├── payments.py  # Payment processing
│   │           ├── inventory.py # Inventory management
│   │           └── health.py    # Health checks
│   ├── core/
│   │   ├── config.py           # Application configuration
│   │   └── security.py         # Security utilities
│   ├── db/
│   │   ├── base.py             # Database base
│   │   ├── session.py          # Database session
│   │   └── models/             # SQLAlchemy models
│   ├── schemas/                # Pydantic schemas
│   └── main.py                 # Application entry point
├── tests/                      # Test files
├── alembic/                    # Database migrations
├── docker-compose.yml          # Docker Compose configuration
├── Dockerfile                  # Docker image definition
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Quick Start

### Using Docker Compose (Recommended)

1. **Clone the repository**
```bash
git clone <repository-url>
cd workspace
```

2. **Create environment file**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the services**
```bash
docker-compose up -d
```

4. **Run database migrations**
```bash
docker-compose exec api alembic upgrade head
```

5. **Access the API**
- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Local Development Setup

1. **Install Python 3.11+**

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up PostgreSQL and Redis**
- Install PostgreSQL 15+
- Install Redis 7+
- Create database: `createdb ecommerce`

5. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your database and Redis URLs
```

6. **Run migrations**
```bash
alembic upgrade head
```

7. **Start the application**
```bash
uvicorn app.main:app --reload
```

## API Documentation

### Authentication

All protected endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <your-token>
```

### Main Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user

#### Users
- `GET /api/v1/users` - List users (admin only)
- `GET /api/v1/users/{user_id}` - Get user by ID
- `PATCH /api/v1/users/{user_id}` - Update user
- `DELETE /api/v1/users/{user_id}` - Delete user (admin only)

#### Products
- `GET /api/v1/products` - List products (with filters)
- `POST /api/v1/products` - Create product (admin only)
- `GET /api/v1/products/{product_id}` - Get product
- `PATCH /api/v1/products/{product_id}` - Update product (admin only)
- `DELETE /api/v1/products/{product_id}` - Delete product (admin only)

#### Orders
- `GET /api/v1/orders` - List orders
- `POST /api/v1/orders` - Create order
- `GET /api/v1/orders/{order_id}` - Get order
- `PATCH /api/v1/orders/{order_id}` - Update order
- `PATCH /api/v1/orders/{order_id}/status` - Update order status (admin only)
- `DELETE /api/v1/orders/{order_id}` - Cancel order

#### Payments
- `GET /api/v1/payments` - List payments
- `POST /api/v1/payments` - Create payment
- `GET /api/v1/payments/{payment_id}` - Get payment
- `PATCH /api/v1/payments/{payment_id}/status` - Update payment status (admin only)

#### Inventory
- `GET /api/v1/inventory` - List inventory (admin only)
- `GET /api/v1/inventory/product/{product_id}` - Get inventory by product
- `POST /api/v1/inventory` - Create inventory (admin only)
- `PATCH /api/v1/inventory/{inventory_id}` - Update inventory (admin only)
- `POST /api/v1/inventory/{inventory_id}/adjust` - Adjust inventory (admin only)

#### Health
- `GET /api/v1/health` - API health check
- `GET /api/v1/health/db` - Database health check

## Database Migrations

### Create a new migration
```bash
alembic revision --autogenerate -m "Description of changes"
```

### Apply migrations
```bash
alembic upgrade head
```

### Rollback migration
```bash
alembic downgrade -1
```

### Show current revision
```bash
alembic current
```

## Testing

### Run all tests
```bash
pytest
```

### Run with coverage
```bash
pytest --cov=app --cov-report=html
```

### Run specific test file
```bash
pytest tests/test_auth.py
```

### Run with verbose output
```bash
pytest -v
```

## Configuration

### Environment Variables

All configuration is done through environment variables. See `.env.example` for all available options.

Key variables:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `SECRET_KEY`: JWT secret key (change in production!)
- `DEBUG`: Enable debug mode (False in production)
- `ALLOWED_ORIGINS`: CORS allowed origins

## Security Features

- **JWT Authentication**: Secure token-based authentication
- **Password Hashing**: Bcrypt for password storage
- **Role-Based Access Control**: Admin and user roles
- **Input Validation**: Pydantic validation for all inputs
- **SQL Injection Prevention**: SQLAlchemy ORM
- **CORS**: Configurable CORS middleware
- **Security Headers**: X-Content-Type-Options, X-Frame-Options, etc.
- **Rate Limiting**: Redis-based rate limiting (configurable)

## API Usage Examples

### Register a new user
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "name": "John Doe",
    "password": "SecurePass123!"
  }'
```

### Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!"
  }'
```

### Create a product (admin only)
```bash
curl -X POST "http://localhost:8000/api/v1/products" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-token>" \
  -d '{
    "name": "Laptop",
    "description": "High-performance laptop",
    "price": 999.99,
    "sku": "LAP-001",
    "category": "Electronics",
    "initial_stock": 50
  }'
```

### Create an order
```bash
curl -X POST "http://localhost:8000/api/v1/orders" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-token>" \
  -d '{
    "shipping_address": "123 Main St, City, State 12345",
    "items": [
      {
        "product_id": "product-id-here",
        "quantity": 2
      }
    ]
  }'
```

## Production Deployment

### Pre-deployment Checklist

1. **Change SECRET_KEY**: Generate a secure random key
2. **Set DEBUG=False**: Disable debug mode
3. **Configure CORS**: Set appropriate allowed origins
4. **Use strong passwords**: For database and Redis
5. **Enable HTTPS**: Use a reverse proxy (nginx, traefik)
6. **Set up monitoring**: Application and database monitoring
7. **Configure backups**: Regular database backups
8. **Review security**: Run security audit

### Docker Production Deployment

```bash
# Build production image
docker build -t ecommerce-api:latest .

# Run with production settings
docker run -d \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@host/db \
  -e SECRET_KEY=your-secure-secret-key \
  -e DEBUG=False \
  --name ecommerce-api \
  ecommerce-api:latest
```

## Development

### Code Style

The project follows PEP 8 style guidelines. Use black for formatting:
```bash
black app/ tests/
```

### Adding New Endpoints

1. Create route in `app/api/routes/v1/`
2. Define schemas in `app/schemas/`
3. Create tests in `tests/`
4. Update documentation

## Troubleshooting

### Database connection errors
- Verify PostgreSQL is running
- Check DATABASE_URL in .env
- Ensure database exists

### Redis connection errors
- Verify Redis is running
- Check REDIS_URL in .env

### Migration errors
- Check alembic.ini configuration
- Verify database connection
- Review migration files

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Create an issue on GitHub
- Check existing issues for solutions
- Review API documentation at `/docs`

## Roadmap

- [ ] Implement email notifications
- [ ] Add Stripe payment integration
- [ ] Implement product search with Elasticsearch
- [ ] Add file upload for product images
- [ ] Implement webhooks for order updates
- [ ] Add GraphQL API
- [ ] Implement real-time order tracking
- [ ] Add admin dashboard
- [ ] Implement multi-currency support
- [ ] Add shipping integration

## Acknowledgments

Built with FastAPI, SQLAlchemy, and modern Python best practices.
