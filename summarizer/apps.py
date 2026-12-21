from django.apps import AppConfig
from django.db import close_old_connections

class SummarizerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "summarizer"
