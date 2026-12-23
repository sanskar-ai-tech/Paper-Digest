from django.urls import path
from . import views

app_name = "summarizer"

urlpatterns = [
    path("", views.home, name="home"),
    path("upload/", views.upload, name="upload"),
    path("history/", views.history, name="history"),
    path("collections/", views.collections_view, name="collections"),
    path("collections/create/", views.collection_create, name="collection_create"),
    path("collections/<uuid:collection_id>/", views.collection_detail, name="collection_detail"),
    path("collections/<uuid:collection_id>/update/", views.collection_update, name="collection_update"),
    path("collections/<uuid:collection_id>/delete/", views.collection_delete, name="collection_delete"),
    path("collections/<uuid:collection_id>/add-paper/", views.collection_add_paper, name="collection_add_paper"),
    path("collections/<uuid:collection_id>/remove-paper/<uuid:paper_id>/", views.collection_remove_paper, name="collection_remove_paper"),
    path("compare/", views.compare_papers, name="compare"),
    path("activity/", views.activity_view, name="activity"),
    path("settings/", views.settings_view, name="settings"),
    path("api/search/", views.global_search, name="global_search"),
    path("paper/<uuid:paper_id>/processing/", views.processing, name="processing"),
    path("paper/<uuid:paper_id>/status/", views.status, name="status"),
    path("paper/<uuid:paper_id>/", views.result, name="result"),
    path("paper/<uuid:paper_id>/download/", views.download, name="download"),
    path("paper/<uuid:paper_id>/reprocess/", views.reprocess, name="reprocess"),
    path("paper/<uuid:paper_id>/delete/", views.delete, name="delete"),
]
