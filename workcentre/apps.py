from django.apps import AppConfig


class WorkcentreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'workcentre'

    def ready(self):
        # Registers the machine background jobs (heartbeat watchdog, pruning).
        from . import jobs  # noqa: F401
