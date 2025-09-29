from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class Company(models.Model):
    name = models.CharField(max_length=255)
    domain = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('operator', 'Operator'),
        ('viewer', 'Viewer'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    is_blocked = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {self.company.name}"


class Product(models.Model):
    sku = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    stock_quantity = models.PositiveIntegerField()
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('approved', 'Approved'),
        ('failed', 'Failed'),
    ]

    reference_code = models.CharField(max_length=255, unique=True, default=uuid.uuid4)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_by = models.ForeignKey(Profile, on_delete=models.CASCADE)
    has_been_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.reference_code}"


class Export(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('ready', 'Ready'),
        ('failed', 'Failed'),
    ]

    requested_by = models.ForeignKey(Profile, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    file = models.FileField(upload_to='exports/', null=True, blank=True)
    note = models.TextField(blank=True)

    def __str__(self):
        return f"Export {self.id} by {self.requested_by.user.username}"


class Feature(models.Model):
    FEATURE_CHOICES = [
        ('order_creation', 'Order Creation'),
        ('bulk_orders', 'Bulk Order Creation'),
        ('order_retry', 'Order Retry'),
        ('exports', 'Data Exports'),
        ('admin_actions', 'Admin Bulk Actions'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    feature_name = models.CharField(max_length=50, choices=FEATURE_CHOICES)
    is_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['company', 'feature_name']

    def __str__(self):
        return f"{self.company.name} - {self.feature_name}: {'Enabled' if self.is_enabled else 'Disabled'}"