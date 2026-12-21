"""Bounded thread executor for in-process Django background work."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from django.db import close_old_connections
from django.conf import settings
from .services.pipeline import run_pipeline

_executor = ThreadPoolExecutor(max_workers=max(1, settings.MAX_WORKERS), thread_name_prefix="paperdigest")
_scheduled = set()
_scheduled_lock = Lock()

def _execute(paper_id, length):
    close_old_connections()
    try:
        run_pipeline(paper_id, length)
    finally:
        close_old_connections()
        with _scheduled_lock:
            _scheduled.discard(str(paper_id))

def submit_paper(paper_id, length):
    """Submit a paper once and return whether it was newly scheduled."""
    paper_key = str(paper_id)
    with _scheduled_lock:
        if paper_key in _scheduled:
            return False
        _scheduled.add(paper_key)
    try:
        _executor.submit(_execute, paper_id, length)
    except Exception:
        with _scheduled_lock:
            _scheduled.discard(paper_key)
        raise
    return True
