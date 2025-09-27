# B2B Logistics Portal

A multi-tenant backend system for a fictional logistics SaaS platform built with Django, Django REST Framework, PostgreSQL, Celery, and Redis.

## Features

- **Multi-tenancy**: Company-based data isolation using domain filtering
- **User Management**: Profile-based roles (admin, operator, viewer)
- **Order Management**: Create, process, and track orders with background tasks
- **Product Management**: Manage products with stock tracking
- **Export Functionality**: Generate CSV exports of orders
- **Admin Interface**: Custom Django admin with company filtering and bulk actions
- **API**: RESTful API with JWT authentication
- **Background Processing**: Celery-based asynchronous tasks
- **Health Checks**: System health monitoring endpoint
- **Dockerized**: Full containerized setup with NGINX reverse proxy

## Tech Stack

- Python 3.9+
- Django 4.2+
- Django REST Framework
- PostgreSQL
- Redis
- Celery
- NGINX
- Docker & Docker Compose

## Setup

1. Clone the repository
2. Ensure Docker and Docker Compose are installed
3. Run the following commands:

```bash
docker-compose up --build
```

4. The application will be available at `http://localhost/`

## API Endpoints

### Authentication
First, obtain a JWT token by posting to `/api/token/`:

**Request:**
```bash
curl -X POST http://localhost/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'
```

**Response:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

Use the `access` token in the Authorization header for all API requests:
```
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
```

**Example API call:**
```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" http://localhost/api/products/
```

### Orders
- `GET /api/orders/` - List orders (operators see only their own)
- `POST /api/orders/` - Create order
- `POST /api/orders/bulk/` - Bulk create orders
- `POST /api/orders/{id}/retry/` - Retry failed order

### Products
- `GET /api/products/` - List active products

### Exports
- `GET /api/exports/` - List user's exports
- `POST /api/exports/` - Create export
- `GET /api/exports/{id}/download/` - Download export file

### Health
- `GET /health/` - System health check

## Sample Data

To create sample data, run the following in the Django shell:

```python
from logistics_app.models import Company, Profile, Product
from django.contrib.auth.models import User

# Create company
company = Company.objects.create(name='Sample Company', domain='sample')

# Create user
user = User.objects.create_user(username='operator', password='password')
profile = Profile.objects.create(user=user, company=company, role='operator')

# Create product
product = Product.objects.create(sku='SAMPLE001', name='Sample Product', stock_quantity=100, company=company)
```

## Order Processing Logic

Orders are processed asynchronously via Celery:

1. Order status set to 'processing'
2. Simulate external service call
3. If quantity <= stock: approve and deduct stock
4. Else: fail
5. Set has_been_processed = True

## Export and Retry Logic

- **Exports**: Generate CSV of all company orders, saved as file
- **Retry**: Reset failed orders to pending and reprocess

## Admin Actions

- Export selected orders
- Approve selected orders
- Retry failed orders
- Deactivate profiles with 3+ failed orders

## Multi-tenancy

Requests are filtered by company using the `X-Company-Domain` header or subdomain. Middleware sets `request.company` for filtering.

## Testing

Run tests with:

```bash
docker-compose exec web python manage.py test
```

## Bonus Features

- CSV product upload via admin (not implemented)
- Company feature toggles (not implemented)
- API rate limiting (not implemented)