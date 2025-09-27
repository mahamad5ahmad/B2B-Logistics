from django.urls import path
from . import views_health

urlpatterns = [
    path('', views_health.health_check, name='health_check'),
]