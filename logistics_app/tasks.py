import logging
from celery import shared_task
from .models import Order, Export, Product
import csv
import io
from django.core.files.base import ContentFile


logger = logging.getLogger(__name__)


@shared_task
def process_order(order_id):
    try:
        order = Order.objects.get(id=order_id)
        logger.info(f"Processing order {order.reference_code}")

        # Mark as processing
        order.status = 'processing'
        order.save()

        # Simulate external call
        # For demo, assume success if quantity <= stock
        if order.quantity <= order.product.stock_quantity:
            order.status = 'approved'
            # Deduct stock
            order.product.stock_quantity -= order.quantity
            order.product.save()
        else:
            order.status = 'failed'

        order.has_been_processed = True
        order.save()

        logger.info(f"Order {order.reference_code} processed: {order.status}")

    except Exception as e:
        logger.error(f"Error processing order {order_id}: {e}")
        order.status = 'failed'
        order.has_been_processed = True
        order.save()


@shared_task
def export_orders(export_id):
    try:
        export = Export.objects.get(id=export_id)
        logger.info(f"Generating export {export.id}")

        # Get orders for the company
        orders = Order.objects.filter(product__company=export.requested_by.company)

        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Reference Code', 'Product', 'Quantity', 'Status', 'Created At'])
        for order in orders:
            writer.writerow([
                order.reference_code,
                order.product.name,
                order.quantity,
                order.status,
                order.created_at
            ])

        # Save file
        content = ContentFile(output.getvalue().encode('utf-8'))
        export.file.save(f'export_{export.id}.csv', content)
        export.status = 'ready'
        export.save()

        logger.info(f"Export {export.id} ready")

        # Simulate notification
        logger.info(f"Notification sent for export {export.id}")

    except Exception as e:
        logger.error(f"Error generating export {export_id}: {e}")
        export.status = 'failed'
        export.save()