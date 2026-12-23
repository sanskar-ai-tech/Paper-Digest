"""Global navigation context for the ResearchIQ shell."""
from django.db.utils import OperationalError, ProgrammingError
from .models import Collection, Paper


def workspace_context(request):
    """Provide real sidebar counters and active job indicators."""
    try:
        total_papers = Paper.objects.count()
        processing_count = Paper.objects.filter(status__in=("PENDING", "PROCESSING")).count()
        collection_count = Collection.objects.count()
        recent_notifications = list(
            Paper.objects.order_by("-created_at")[:5]
        )
    except (OperationalError, ProgrammingError):
        total_papers = 0
        processing_count = 0
        collection_count = 0
        recent_notifications = []

    return {
        "nav_total_papers": total_papers,
        "nav_processing_count": processing_count,
        "nav_collection_count": collection_count,
        "nav_notifications": recent_notifications,
    }
