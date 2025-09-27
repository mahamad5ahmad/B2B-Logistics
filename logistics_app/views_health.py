import logging
from django.http import JsonResponse
from django.db import connection
import redis
# We need to import the Celery app instance from our project
from logistics.celery import app as celery_app


logger = logging.getLogger(__name__)


def health_check(request):
    health_status = {
        'status': 'healthy',
        'services': {}
    }

    # Check DB
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_status['services']['database'] = 'healthy'
    except Exception as e:
        logger.error(f"DB health check failed: {e}")
        health_status['services']['database'] = 'unhealthy'
        health_status['status'] = 'unhealthy'

    # Check Redis
    try:
        r = redis.Redis(host='redis', port=6379, db=0)
        r.ping()
        health_status['services']['redis'] = 'healthy'
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status['services']['redis'] = 'unhealthy'
        health_status['status'] = 'unhealthy'

    # --- START: CELERY CHECK ---
    # Check Celery by pinging the workers
    try:
        # The 'ping' command asks active workers for a reply.
        # We add a timeout to ensure the health check is fast.
        workers = celery_app.control.ping(timeout=1.0)

        # The ping returns a list of workers that replied.
        # If the list is empty, no workers are available.
        if workers:
            health_status['services']['celery'] = 'healthy'
        else:
            raise Exception("No Celery workers responded.")

    except Exception as e:
        logger.error(f"Celery health check failed: {e}")
        health_status['services']['celery'] = 'unhealthy'
        health_status['status'] = 'unhealthy'
    # --- END: MODIFIED CELERY CHECK ---

    status_code = 200 if health_status['status'] == 'healthy' else 503
    return JsonResponse(health_status, status=status_code)