from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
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
        profile = Profile.objects.get(user=self.request.user)
        order = serializer.save(created_by=profile)
        process_order.delay(order.id)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsAdminOrOperator])
    def retry(self, request, pk=None):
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
        orders_data = request.data.get('orders', [])
        orders = []
        profile = Profile.objects.get(user=self.request.user)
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