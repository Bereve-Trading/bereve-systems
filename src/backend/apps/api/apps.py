from django.apps import AppConfig
from django_asgi_lifespan.register import register_lifespan_manager

from . import aiohttp_lifespan_manager


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.api'
    verbose_name = 'Backend API'

    def ready(self):
        register_lifespan_manager(context_manager=aiohttp_lifespan_manager)
