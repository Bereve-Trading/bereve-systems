from django.apps import AppConfig


class SessionBotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.session_bot'
    verbose_name = 'Session Bot'

    def ready(self):
        import apps.session_bot.signals  # noqa: F401