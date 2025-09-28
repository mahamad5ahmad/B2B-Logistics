from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Company, Profile, Product, Order, Export 


class ModelTestCase(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Test Company', domain='test')
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.profile = Profile.objects.create(user=self.user, company=self.company, role='operator')
        self.product = Product.objects.create(sku='TEST001', name='Test Product', stock_quantity=100, company=self.company)

    def test_order_creation(self):
        order = Order.objects.create(product=self.product, quantity=10, created_by=self.profile)
        self.assertEqual(order.status, 'pending')
        self.assertFalse(order.has_been_processed)

class APITestCase(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Test Company', domain='test')
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.profile = Profile.objects.create(user=self.user, company=self.company, role='operator')
        self.product = Product.objects.create(sku='TEST001', name='Test Product', stock_quantity=100, company=self.company)
        self.client.force_authenticate(user=self.user)
        # Add company domain header for multi-tenancy
        self.client.defaults['HTTP_X_COMPANY_DOMAIN'] = 'test'

    def test_order_creation_api(self):
        data = {'product': self.product.id, 'quantity': 10}
        response = self.client.post('/api/orders/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.count(), 1)

    def test_permissions(self):
        # Test that user can only see their company's products
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_admin_actions(self):
        # Create admin user
        admin_user = User.objects.create_user(username='admin', password='admin')
        admin_profile = Profile.objects.create(user=admin_user, company=self.company, role='admin')
        self.client.force_authenticate(user=admin_user)

        # Create order
        order = Order.objects.create(product=self.product, quantity=10, created_by=self.profile)
        # Test approve action (would need to be tested via admin interface, but for API)
        # For now, just check permissions
        response = self.client.get('/api/orders/')
        self.assertEqual(len(response.data), 1)  # Admin can see all orders



class TaskTestCase(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Test Company', domain='test')
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.profile = Profile.objects.create(user=self.user, company=self.company, role='operator')
        self.product = Product.objects.create(sku='TEST001', name='Test Product', stock_quantity=100, company=self.company)

    def test_order_processing_task(self):
        from .tasks import process_order
        order = Order.objects.create(product=self.product, quantity=10, created_by=self.profile)
        process_order(order.id)
        order.refresh_from_db()
        self.assertEqual(order.status, 'approved')
        self.assertTrue(order.has_been_processed)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 90)