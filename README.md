# B2B Logistics Portal

Multi-tenant Django backend for logistics SaaS with JWT auth, Celery tasks, and Docker deployment.

## 🚀 Quick Start

```bash
# Start services
docker-compose up -d

# Check status
docker-compose ps

# Run migrations
docker-compose run --rm web python manage.py makemigrations
docker-compose run --rm web python manage.py migrate

# Create admin user
docker-compose run --rm web python manage.py createsuperuser --username admin --email admin@example.com

# Load sample data
docker-compose exec web python create_sample_data.py

# Restart with changes
docker-compose up -d --build
```

## 📡 API Usage

Use Postman directly. Base URL: `http://localhost/api/`
Use the collection attached to this repository:"B2B Logistics.postman_collection.json"
### Authentication
```bash
POST /api/token/
{
  "username": "admin",
  "password": "your_password"
}
```

**Sample Response:**
```json
{
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc1OTYwMTMwNCwiaWF0IjoxNzU4OTk2NTA0LCJqdGkiOiI1NDA2Yzk0NmNkYTM0ZGRjYTU4ZDNlMzQ4OTFmNDg1MSIsInVzZXJfaWQiOjF9.a8hFCkbjKsVne04TT4d6hJyg6UYSNEwpa2--CTMo07A",
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzU5MjU1NzA0LCJpYXQiOjE3NTg5OTY1MDQsImp0aSI6ImYxNTZjMmQzOTQyMDQyMWJiNjE4Y2MxMDhlNmJiNjllIiwidXNlcl9pZCI6MX0.sMUCL5MZP-ucKKao6BrFQegwOne83aQmsoSs4ghrK24"
}
```

### Key Endpoints
- `GET /api/products/` - List products
- `POST /api/orders/` - Create order
- `GET /api/orders/` - List orders
- `POST /api/orders/bulk/` - Bulk orders
- `POST /api/orders/{id}/retry/` - Retry failed order
- `POST /api/exports/` - Create export
- `GET /health/` - Health check

## 🏗️ Architecture

- **Multi-tenancy**: Company-based isolation via middleware
- **Background Tasks**: Celery + Redis for order processing
- **Rate Limiting**: Redis-backed API limits
- **Feature Toggles**: Per-company feature control
- **Admin Interface**: Django admin at `/admin/`

## 🧪 Testing

```bash
docker-compose exec web python manage.py test
```

## 📋 Features

✅ Multi-tenant companies with domain filtering
✅ JWT authentication with role-based permissions
✅ Asynchronous order processing with Celery
✅ CSV export generation
✅ Admin bulk actions
✅ API rate limiting
✅ Feature toggles
✅ Health monitoring
✅ Docker containerization