from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.core.cache import cache
from .models import Product, Order, Export, Profile
from .serializers import ProductSerializer, OrderSerializer, OrderCreateSerializer, ExportSerializer
from .permissions import IsCompanyMember, IsAdminOrOperator, IsProfileOwner
from .tasks import process_order, export_orders


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated, IsCompanyMember]

    def get_queryset(self):
        return Product.objects.filter(company=self.request.company, is_active=True)


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsCompanyMember]

    def get_queryset(self):
        profile = Profile.objects.get(user=self.request.user)
        if profile.role == 'admin':
            return Order.objects.filter(product__company=self.request.company)
        else:
            return Order.objects.filter(created_by=profile)

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer

    def perform_create(self, serializer):
        # Feature check
        if hasattr(self.request, 'is_feature_enabled') and not self.request.is_feature_enabled('order_creation'):
            return Response(
                {'error': 'Order creation feature is not enabled for your company'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Rate limiting
        user_id = getattr(self.request.user, 'id', None)
        cache_key = f"rate_limit:user:{user_id}:order_create" if user_id else f"rate_limit:ip:{self.request.META.get('REMOTE_ADDR', 'unknown')}:order_create"
        current_count = cache.get(cache_key, 0)
        if current_count >= 5:  # burst limit
            return Response(
                {'error': 'Rate limit exceeded. Please try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        cache.set(cache_key, current_count + 1, timeout=60)

        profile = Profile.objects.get(user=self.request.user)
        order = serializer.save(created_by=profile)
        process_order.delay(order.id)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAdminOrOperator])
    def retry(self, request, pk=None):
        # Feature check
        if hasattr(request, 'is_feature_enabled') and not request.is_feature_enabled('order_retry'):
            return Response(
                {'error': 'Order retry feature is not enabled for your company'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Rate limiting
        user_id = getattr(request.user, 'id', None)
        cache_key = f"rate_limit:user:{user_id}:order_retry" if user_id else f"rate_limit:ip:{request.META.get('REMOTE_ADDR', 'unknown')}:order_retry"
        current_count = cache.get(cache_key, 0)
        if current_count >= 2:  # burst limit
            return Response(
                {'error': 'Rate limit exceeded. Please try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        cache.set(cache_key, current_count + 1, timeout=60)

        order = self.get_object()
        if order.has_been_processed:
            order.has_been_processed = False
            order.status = 'pending'
            order.save()
            process_order.delay(order.id)
            return Response({'status': 'Order retry initiated'})
        return Response({'error': 'Order has not been processed yet'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsAdminOrOperator])
    def bulk(self, request):
        # Feature check
        if hasattr(request, 'is_feature_enabled') and not request.is_feature_enabled('bulk_orders'):
            return Response(
                {'error': 'Bulk orders feature is not enabled for your company'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Rate limiting
        user_id = getattr(request.user, 'id', None)
        cache_key = f"rate_limit:user:{user_id}:bulk_orders" if user_id else f"rate_limit:ip:{request.META.get('REMOTE_ADDR', 'unknown')}:bulk_orders"
        current_count = cache.get(cache_key, 0)
        if current_count >= 1:  # burst limit
            return Response(
                {'error': 'Rate limit exceeded. Please try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        cache.set(cache_key, current_count + 1, timeout=60)

        orders_data = request.data.get('orders', [])
        orders = []
        profile = Profile.objects.get(user=request.user)
        for order_data in orders_data:
            serializer = OrderCreateSerializer(data=order_data)
            if serializer.is_valid():
                order = serializer.save(created_by=profile)
                orders.append(order)
                process_order.delay(order.id)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return Response({'created_orders': len(orders)})


class ExportViewSet(viewsets.ModelViewSet):
    queryset = Export.objects.all()
    serializer_class = ExportSerializer
    permission_classes = [IsAuthenticated, IsCompanyMember]

    def get_queryset(self):
        profile = Profile.objects.get(user=self.request.user)
        return Export.objects.filter(requested_by=profile)

    def perform_create(self, serializer):
        # Feature check
        if hasattr(self.request, 'is_feature_enabled') and not self.request.is_feature_enabled('exports'):
            return Response(
                {'error': 'Exports feature is not enabled for your company'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Rate limiting
        user_id = getattr(self.request.user, 'id', None)
        cache_key = f"rate_limit:user:{user_id}:exports" if user_id else f"rate_limit:ip:{self.request.META.get('REMOTE_ADDR', 'unknown')}:exports"
        current_count = cache.get(cache_key, 0)
        if current_count >= 1:  # burst limit
            return Response(
                {'error': 'Rate limit exceeded. Please try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        cache.set(cache_key, current_count + 1, timeout=60)

        profile = Profile.objects.get(user=self.request.user)
        export = serializer.save(requested_by=profile)
        export_orders.delay(export.id)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        export = self.get_object()
        if export.status == 'ready' and export.file:
            # Return file
            pass
        return Response({'error': 'Export not ready'}, status=status.HTTP_400_BAD_REQUEST)