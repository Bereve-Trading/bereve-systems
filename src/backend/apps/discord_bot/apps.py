from django.apps import AppConfig


class DiscordBotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.discord_bot'
    verbose_name = 'Discord Bot'

    def ready(self):
        import apps.discord_bot.signals  # noqa: F401