from django.urls import path
from . import views

app_name = "summarizer"

urlpatterns = [
    path("", views.home, name="home"),
    path("upload/", views.upload, name="upload"),
    path("history/", views.history, name="history"),
    path("paper/<uuid:paper_id>/processing/", views.processing, name="processing"),
    path("paper/<uuid:paper_id>/status/", views.status, name="status"),
    path("paper/<uuid:paper_id>/", views.result, name="result"),
    path("paper/<uuid:paper_id>/download/", views.download, name="download"),
    path("paper/<uuid:paper_id>/reprocess/", views.reprocess, name="reprocess"),
    path("paper/<uuid:paper_id>/delete/", views.delete, name="delete"),
]
