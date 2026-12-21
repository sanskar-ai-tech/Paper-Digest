"""Run one-time interrupted-job recovery after the database is available."""
from threading import Lock

from .models import Paper

_recovery_lock = Lock()
_recovery_complete = False


class InterruptedJobRecoveryMiddleware:
    """Mark jobs left by the preceding application run as failed on first request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        global _recovery_complete
        if not _recovery_complete:
            with _recovery_lock:
                if not _recovery_complete:
                    Paper.objects.filter(status="PROCESSING").update(
                        status="FAILED",
                        progress_percent=0,
                        current_step="Interrupted",
                        error_message="Processing was interrupted by an application restart.",
                    )
                    _recovery_complete = True
        return self.get_response(request)
