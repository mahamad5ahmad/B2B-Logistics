#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'logistics.settings')
django.setup()

from logistics_app.models import Company, Profile, Product
from django.contrib.auth.models import User

# Create company
company, created = Company.objects.get_or_create(
    domain='localhost',
    defaults={'name': 'Default Company', 'is_active': True}
)

# Create admin profile
user = User.objects.get(username='admin')
profile, created = Profile.objects.get_or_create(
    user=user,
    defaults={'company': company, 'role': 'admin'}
)

# Create sample product
product, created = Product.objects.get_or_create(
    sku='SAMPLE001',
    defaults={
        'name': 'Sample Product',
        'stock_quantity': 100,
        'company': company,
        'is_active': True
    }
)

print("Sample data created successfully!")