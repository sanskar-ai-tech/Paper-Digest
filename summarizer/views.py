from collections import Counter
from datetime import timedelta
from pathlib import Path
import re

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .background import submit_paper
from .exports import download_summary
from .forms import PaperUploadForm
from .models import Collection, Paper, Summary

COLLECTION_COLORS = {
    "violet": "Violet",
    "blue": "Blue",
    "emerald": "Emerald",
    "amber": "Amber",
    "rose": "Rose",
    "cyan": "Cyan",
}


def _section_outline(sections):
    """Build a nested outline from original numeric heading prefixes."""
    items = []
    numbered_nodes = {}
    for section in sections:
        heading = section.original_heading.strip() or section.name
        match = re.match(r"^\s*(\d+(?:\.\d+)*)", heading)
        node = {"section": section, "label": heading, "children": []}
        if match:
            number = match.group(1)
            parent_number = number.rsplit(".", 1)[0] if "." in number else None
            parent = numbered_nodes.get(parent_number)
            (parent["children"] if parent else items).append(node)
            numbered_nodes[number] = node
        else:
            items.append(node)
    return items


def _build_activity_events(limit=20, event_filter=""):
    """Build a chronological activity feed strictly from real database records."""
    events = []
    papers = Paper.objects.select_related("summary").order_by("-created_at")[:60]
    for paper in papers:
        events.append({
            "kind": "upload",
            "title": paper.title,
            "subtitle": f"Uploaded {paper.original_filename}",
            "timestamp": paper.created_at,
            "status": paper.status,
            "url": reverse("summarizer:result", args=[paper.id]) if paper.status in ("DONE", "FAILED") else reverse("summarizer:processing", args=[paper.id]),
            "meta": f"{paper.page_count} pages" if paper.page_count else "PDF queued",
        })
        if hasattr(paper, "summary") and paper.status == "DONE":
            events.append({
                "kind": "summary",
                "title": paper.title,
                "subtitle": f"Generated {paper.summary.summary_length_setting.title()} summary ({paper.summary.processing_time:.2f}s)",
                "timestamp": paper.summary.created_at,
                "status": "DONE",
                "url": reverse("summarizer:result", args=[paper.id]),
                "meta": f"{len(paper.summary.keywords)} keywords extracted",
            })
        elif paper.status == "FAILED":
            events.append({
                "kind": "failed",
                "title": paper.title,
                "subtitle": paper.error_message or "Processing encountered an error",
                "timestamp": paper.created_at,
                "status": "FAILED",
                "url": reverse("summarizer:result", args=[paper.id]),
                "meta": paper.current_step or "Failed",
            })

    collections = Collection.objects.annotate(paper_total=Count("papers")).order_by("-created_at")[:30]
    for collection in collections:
        events.append({
            "kind": "collection",
            "title": collection.name,
            "subtitle": f"Created collection ({collection.paper_total} paper{'s' if collection.paper_total != 1 else ''})",
            "timestamp": collection.created_at,
            "status": "COLLECTION",
            "url": reverse("summarizer:collection_detail", args=[collection.id]),
            "meta": collection.color.title(),
        })

    if event_filter in {"upload", "summary", "failed", "collection"}:
        events = [event for event in events if event["kind"] == event_filter]

    events.sort(key=lambda item: item["timestamp"], reverse=True)
    return events[:limit]


def _greeting_for_hour():
    hour = timezone.localtime().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def _corpus_analytics():
    """Calculate dashboard metrics and chart data strictly from persisted records."""
    all_papers = Paper.objects.select_related("summary")
    total_papers = all_papers.count()
    done_papers = all_papers.filter(status="DONE").count()
    processing_papers = all_papers.filter(status__in=("PENDING", "PROCESSING")).count()
    failed_papers = all_papers.filter(status="FAILED").count()
    week_ago = timezone.now() - timedelta(days=7)
    this_week = all_papers.filter(created_at__gte=week_ago).count()
    total_collections = Collection.objects.count()
    aggregates = all_papers.aggregate(
        total_pages=Sum("page_count"),
        total_words=Sum("word_count"),
    )
    avg_time = Summary.objects.aggregate(avg_time=Avg("processing_time"))["avg_time"] or 0

    keyword_counter = Counter()
    length_counter = Counter()
    for summary in Summary.objects.all():
        length_counter[summary.summary_length_setting] += 1
        for kw in summary.keywords or []:
            if isinstance(kw, str) and kw.strip():
                keyword_counter[kw.strip().lower()] += 1

    top_keywords = [
        {"label": kw, "count": count}
        for kw, count in keyword_counter.most_common(10)
    ]
    max_kw = top_keywords[0]["count"] if top_keywords else 1
    for item in top_keywords:
        item["percent"] = round((item["count"] / max_kw) * 100)

    status_breakdown = [
        {"label": "Completed", "key": "done", "count": done_papers,
         "percent": round((done_papers / total_papers) * 100) if total_papers else 0},
        {"label": "Processing", "key": "processing", "count": processing_papers,
         "percent": round((processing_papers / total_papers) * 100) if total_papers else 0},
        {"label": "Failed", "key": "failed", "count": failed_papers,
         "percent": round((failed_papers / total_papers) * 100) if total_papers else 0},
    ]

    length_breakdown = [
        {"label": "Short", "count": length_counter.get("SHORT", 0)},
        {"label": "Medium", "count": length_counter.get("MEDIUM", 0)},
        {"label": "Detailed", "count": length_counter.get("DETAILED", 0)},
    ]
    max_len = max((item["count"] for item in length_breakdown), default=0) or 1
    for item in length_breakdown:
        item["percent"] = round((item["count"] / max_len) * 100)

    # Papers analyzed over the last 7 days (real daily counts)
    today = timezone.localtime().date()
    seven_days_start = timezone.make_aware(
        timezone.datetime.combine(today - timedelta(days=6), timezone.datetime.min.time())
    )
    daily_activity = []
    daily_counts = Counter()
    for paper in all_papers.filter(created_at__gte=seven_days_start):
        daily_counts[timezone.localtime(paper.created_at).date()] += 1
    max_daily = max(daily_counts.values(), default=0) or 1
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        count = daily_counts.get(day, 0)
        daily_activity.append({
            "label": day.strftime("%a"),
            "date": day.strftime("%b %d"),
            "count": count,
            "percent": round((count / max_daily) * 100) if count else 6,
        })

    return {
        "total_papers": total_papers,
        "done_papers": done_papers,
        "processing_papers": processing_papers,
        "failed_papers": failed_papers,
        "this_week": this_week,
        "total_collections": total_collections,
        "total_pages": aggregates["total_pages"] or 0,
        "total_words": aggregates["total_words"] or 0,
        "avg_processing_time": avg_time,
        "top_keywords": top_keywords,
        "status_breakdown": status_breakdown,
        "length_breakdown": length_breakdown,
        "daily_activity": daily_activity,
    }


def _safe_redirect(request, fallback_url):
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or ""
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect(fallback_url)


def home(request):
    analytics = _corpus_analytics()
    recent_papers = (
        Paper.objects.select_related("summary")
        .prefetch_related("collections")
        .order_by("-created_at")[:6]
    )
    collections = Collection.objects.annotate(paper_count=Count("papers")).order_by("-updated_at")[:4]
    activity = _build_activity_events(limit=6)
    return render(request, "summarizer/home.html", {
        "form": PaperUploadForm(),
        "greeting": _greeting_for_hour(),
        "stats": analytics,
        "recent_papers": recent_papers,
        "collections": collections,
        "activity_events": activity,
        "max_upload_mb": settings.MAX_UPLOAD_SIZE // (1024 * 1024),
        "page_title": "Dashboard",
    })


def upload(request):
    if request.method != "POST":
        recent_uploads = Paper.objects.select_related("summary").order_by("-created_at")[:4]
        return render(request, "summarizer/upload.html", {
            "form": PaperUploadForm(),
            "recent_uploads": recent_uploads,
            "max_upload_mb": settings.MAX_UPLOAD_SIZE // (1024 * 1024),
            "page_title": "Upload Paper",
        })
    form = PaperUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, str(error))
        return render(request, "summarizer/home.html", {
            "form": form,
            "greeting": _greeting_for_hour(),
            "stats": _corpus_analytics(),
            "recent_papers": Paper.objects.select_related("summary").order_by("-created_at")[:6],
            "collections": Collection.objects.annotate(paper_count=Count("papers")).order_by("-updated_at")[:4],
            "activity_events": _build_activity_events(limit=6),
            "max_upload_mb": settings.MAX_UPLOAD_SIZE // (1024 * 1024),
            "page_title": "Dashboard",
        }, status=400)
    paper = form.save(commit=False)
    paper.original_filename = paper.pdf_file.name
    paper.title = Path(paper.original_filename).stem
    paper.status = "PROCESSING"
    paper.progress_percent = 5
    paper.current_step = "Initializing"
    paper.save()
    try:
        submit_paper(paper.id, form.cleaned_data["summary_length"])
    except Exception as exc:
        paper.status = "FAILED"
        paper.current_step = "Failed"
        paper.error_message = f"Could not start paper processing: {exc}"
        paper.save(update_fields=["status", "current_step", "error_message"])
        messages.error(request, paper.error_message)
        return redirect("summarizer:result", paper_id=paper.id)
    return redirect("summarizer:processing", paper_id=paper.id)


def processing(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    return render(request, "summarizer/processing.html", {
        "paper": paper,
        "page_title": "Processing Paper",
    })


def status(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    return JsonResponse({
        "status": paper.status,
        "progress_percent": paper.progress_percent,
        "current_step": paper.current_step,
        "error_message": paper.error_message or None,
    })


def result(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    if paper.status == "PROCESSING" or paper.status == "PENDING":
        return redirect("summarizer:processing", paper_id=paper.id)
    if paper.status == "FAILED":
        return render(request, "summarizer/detail.html", {
            "paper": paper,
            "page_title": "Processing Failed",
        }, status=200)
    if not hasattr(paper, "summary"):
        return redirect("summarizer:processing", paper_id=paper.id)
    summary = paper.summary
    sections = list(paper.sections.all())
    summary_sentences = list(summary.sentences.all())
    rouge_percentages = {
        name: ((getattr(summary, name) or {}).get("f1") or 0) * 100
        for name in ("rouge_1", "rouge_2", "rouge_l")
    }
    reading_minutes = max(1, round((paper.word_count or 0) / 230))
    summary_words = sum(
        len((getattr(summary, field) or "").split())
        for field in ("tldr", "problem", "method", "dataset_setup", "results", "limitations", "conclusion")
    )
    compression_ratio = (
        round((1 - (summary_words / paper.word_count)) * 100, 1)
        if paper.word_count and summary_words < paper.word_count
        else 0
    )
    all_collections = Collection.objects.annotate(paper_count=Count("papers")).order_by("name")
    paper_collection_ids = set(paper.collections.values_list("id", flat=True))
    return render(request, "summarizer/result.html", {
        "paper": paper,
        "summary": summary,
        "sections": sections,
        "section_outline": _section_outline(sections),
        "summary_sentences": summary_sentences,
        "rouge_percentages": rouge_percentages,
        "reading_minutes": reading_minutes,
        "summary_words": summary_words,
        "compression_ratio": compression_ratio,
        "all_collections": all_collections,
        "paper_collection_ids": paper_collection_ids,
        "page_title": "Paper Analysis",
    })


def history(request):
    papers = Paper.objects.all().select_related("summary").prefetch_related("collections")
    total_all = papers.count()
    done_count = papers.filter(status="DONE").count()
    processing_count = papers.filter(status__in=("PENDING", "PROCESSING")).count()
    failed_count = papers.filter(status="FAILED").count()

    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    collection_filter = request.GET.get("collection", "").strip()
    view_mode = request.GET.get("view", "table").strip().lower()
    if view_mode not in {"table", "grid"}:
        view_mode = "table"

    if query:
        papers = papers.filter(
            Q(title__icontains=query) | Q(authors__icontains=query) | Q(original_filename__icontains=query)
        )
    if status_filter:
        papers = papers.filter(status=status_filter)
    selected_collection = None
    if collection_filter:
        selected_collection = Collection.objects.filter(pk=collection_filter).first()
        if selected_collection:
            papers = papers.filter(collections=selected_collection)

    sort_orders = {
        "newest": ("-created_at",),
        "oldest": ("created_at",),
        "title": ("title", "-created_at"),
        "title_desc": ("-title", "-created_at"),
        "authors": ("authors", "title"),
        "authors_desc": ("-authors", "title"),
        "status": ("status", "-created_at"),
        "status_desc": ("-status", "-created_at"),
    }
    sort = request.GET.get("sort", "newest")
    if sort not in sort_orders:
        sort = "newest"
    papers = papers.order_by(*sort_orders[sort])
    paginator = Paginator(papers, 10)
    page = paginator.get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    history_url = reverse("summarizer:history")

    def page_url(page_number):
        params = query_params.copy()
        params["page"] = page_number
        return f"{history_url}?{params.urlencode()}"

    def sort_url(ascending, descending):
        params = query_params.copy()
        params["sort"] = descending if sort == ascending else ascending
        params.pop("page", None)
        return f"{history_url}?{params.urlencode()}"

    def view_url(target_view):
        params = query_params.copy()
        params["view"] = target_view
        params.pop("page", None)
        return f"{history_url}?{params.urlencode()}"

    return render(request, "summarizer/history.html", {
        "page_obj": page,
        "query": query,
        "status_filter": status_filter,
        "collection_filter": collection_filter,
        "selected_collection": selected_collection,
        "all_collections": Collection.objects.order_by("name"),
        "view_mode": view_mode,
        "sort": sort,
        "total_all": total_all,
        "done_count": done_count,
        "processing_count": processing_count,
        "failed_count": failed_count,
        "previous_page_url": page_url(page.previous_page_number()) if page.has_previous() else "",
        "next_page_url": page_url(page.next_page_number()) if page.has_next() else "",
        "table_view_url": view_url("table"),
        "grid_view_url": view_url("grid"),
        "sort_urls": {
            "title": sort_url("title", "title_desc"),
            "authors": sort_url("authors", "authors_desc"),
            "created_at": sort_url("oldest", "newest"),
            "status": sort_url("status", "status_desc"),
        },
        "page_title": "My Research Papers",
    })


def download(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    if not hasattr(paper, "summary"):
        messages.error(request, "Summary is not available yet.")
        return redirect("summarizer:processing", paper_id=paper.id)
    export_format = request.GET.get("format", "txt").lower()
    if export_format not in {"pdf", "txt", "markdown", "md"}:
        export_format = "txt"
    return download_summary(paper.summary, export_format)


@require_POST
def reprocess(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    if paper.status in {"PENDING", "PROCESSING"}:
        return redirect("summarizer:processing", paper_id=paper.id)
    length = paper.summary.summary_length_setting if hasattr(paper, "summary") else "MEDIUM"
    paper.status = "PROCESSING"
    paper.progress_percent = 5
    paper.current_step = "Initializing"
    paper.error_message = ""
    paper.save(update_fields=["status", "progress_percent", "current_step", "error_message"])
    try:
        submit_paper(paper.id, length)
    except Exception as exc:
        paper.status = "FAILED"
        paper.current_step = "Failed"
        paper.error_message = f"Could not start paper processing: {exc}"
        paper.save(update_fields=["status", "current_step", "error_message"])
        messages.error(request, paper.error_message)
        return redirect("summarizer:result", paper_id=paper.id)
    return redirect("summarizer:processing", paper_id=paper.id)


@require_POST
def delete(request, paper_id):
    paper = get_object_or_404(Paper, pk=paper_id)
    if paper.pdf_file:
        paper.pdf_file.delete(save=False)
    paper.delete()
    messages.success(request, "Paper deleted successfully.")
    return redirect("summarizer:history")


# --- Research Collections (persistent CRUD) ---

def collections_view(request):
    collections = (
        Collection.objects.annotate(paper_count=Count("papers"))
        .prefetch_related("papers")
        .order_by("-updated_at", "name")
    )
    available_papers = Paper.objects.select_related("summary").order_by("-created_at")
    return render(request, "summarizer/collections.html", {
        "collections": collections,
        "collection_colors": COLLECTION_COLORS,
        "available_papers": available_papers,
        "page_title": "Research Collections",
    })


@require_POST
def collection_create(request):
    name = request.POST.get("name", "").strip()
    description = request.POST.get("description", "").strip()
    color = request.POST.get("color", "violet").strip().lower()
    if color not in COLLECTION_COLORS:
        color = "violet"
    if not name:
        messages.error(request, "Collection name is required.")
        return _safe_redirect(request, reverse("summarizer:collections"))
    collection = Collection.objects.create(
        name=name[:120],
        description=description[:500],
        color=color,
    )
    paper_id = request.POST.get("paper_id", "").strip()
    if paper_id:
        paper = Paper.objects.filter(pk=paper_id).first()
        if paper:
            collection.papers.add(paper)
    messages.success(request, f'Collection "{collection.name}" created.')
    return _safe_redirect(request, reverse("summarizer:collection_detail", args=[collection.id]))


def collection_detail(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    papers = collection.papers.select_related("summary").order_by("-created_at")
    existing_ids = set(papers.values_list("id", flat=True))
    addable_papers = Paper.objects.exclude(id__in=existing_ids).select_related("summary").order_by("-created_at")
    return render(request, "summarizer/collection_detail.html", {
        "collection": collection,
        "papers": papers,
        "addable_papers": addable_papers,
        "collection_colors": COLLECTION_COLORS,
        "page_title": collection.name,
    })


@require_POST
def collection_update(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    name = request.POST.get("name", "").strip()
    description = request.POST.get("description", "").strip()
    color = request.POST.get("color", collection.color).strip().lower()
    if not name:
        messages.error(request, "Collection name cannot be empty.")
        return _safe_redirect(request, reverse("summarizer:collection_detail", args=[collection.id]))
    collection.name = name[:120]
    collection.description = description[:500]
    collection.color = color if color in COLLECTION_COLORS else collection.color
    collection.save(update_fields=["name", "description", "color", "updated_at"])
    messages.success(request, f'Updated "{collection.name}".')
    return _safe_redirect(request, reverse("summarizer:collection_detail", args=[collection.id]))


@require_POST
def collection_delete(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    name = collection.name
    collection.delete()
    messages.success(request, f'Collection "{name}" deleted.')
    return redirect("summarizer:collections")


@require_POST
def collection_add_paper(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    paper_id = request.POST.get("paper_id", "").strip()
    paper = get_object_or_404(Paper, pk=paper_id)
    collection.papers.add(paper)
    collection.save(update_fields=["updated_at"])
    messages.success(request, f'Added "{paper.title}" to "{collection.name}".')
    return _safe_redirect(request, reverse("summarizer:collection_detail", args=[collection.id]))


@require_POST
def collection_remove_paper(request, collection_id, paper_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    paper = get_object_or_404(Paper, pk=paper_id)
    collection.papers.remove(paper)
    collection.save(update_fields=["updated_at"])
    messages.success(request, f'Removed "{paper.title}" from "{collection.name}".')
    return _safe_redirect(request, reverse("summarizer:collection_detail", args=[collection.id]))


# --- Compare Research Papers (real DB structured summaries) ---

def compare_papers(request):
    done_papers = list(
        Paper.objects.filter(status="DONE", summary__isnull=False)
        .select_related("summary")
        .order_by("-created_at")
    )
    selected_ids = []
    for raw in request.GET.getlist("papers"):
        for piece in raw.split(","):
            piece = piece.strip()
            if piece and piece not in selected_ids:
                selected_ids.append(piece)

    # Filter to valid existing completed papers, max 4 side-by-side
    by_id = {str(p.id): p for p in done_papers}
    selected_papers = [by_id[pid] for pid in selected_ids if pid in by_id][:4]
    if not selected_papers and len(done_papers) >= 2 and "papers" not in request.GET:
        selected_papers = done_papers[:2]

    comparison_rows = []
    shared_keywords = []
    unique_keywords = {}
    keyword_similarity = None

    if len(selected_papers) >= 2:
        sections = (
            ("Quick Summary", "tldr"),
            ("Research Problem", "problem"),
            ("Proposed Methodology", "method"),
            ("Dataset & Setup", "dataset_setup"),
            ("Key Results", "results"),
            ("Limitations & Future Scope", "limitations"),
            ("Conclusion", "conclusion"),
        )
        for label, field in sections:
            comparison_rows.append({
                "label": label,
                "values": [
                    {
                        "paper_id": str(paper.id),
                        "text": getattr(paper.summary, field) or "Not explicitly specified in the paper.",
                    }
                    for paper in selected_papers
                ],
            })

        kw_sets = []
        for paper in selected_papers:
            kw_set = {kw.strip().lower() for kw in (paper.summary.keywords or []) if isinstance(kw, str) and kw.strip()}
            kw_sets.append(kw_set)
        shared_set = set.intersection(*kw_sets) if kw_sets else set()
        union_set = set.union(*kw_sets) if kw_sets else set()
        shared_keywords = sorted(shared_set)
        keyword_similarity = round((len(shared_set) / len(union_set)) * 100) if union_set else 0
        for paper, kw_set in zip(selected_papers, kw_sets):
            unique_keywords[str(paper.id)] = sorted(kw_set - shared_set)

    selected_id_set = {str(p.id) for p in selected_papers}
    return render(request, "summarizer/compare.html", {
        "done_papers": done_papers,
        "selected_papers": selected_papers,
        "selected_id_set": selected_id_set,
        "comparison_rows": comparison_rows,
        "shared_keywords": shared_keywords,
        "unique_keywords": unique_keywords,
        "keyword_similarity": keyword_similarity,
        "page_title": "Compare Papers",
    })


# --- Recent Activity ---

def activity_view(request):
    event_filter = request.GET.get("type", "").strip().lower()
    if event_filter not in {"upload", "summary", "failed", "collection"}:
        event_filter = ""
    events = _build_activity_events(limit=60, event_filter=event_filter)
    return render(request, "summarizer/activity.html", {
        "events": events,
        "event_filter": event_filter,
        "page_title": "Recent Activity",
    })


# --- Settings & System Info ---

def settings_view(request):
    analytics = _corpus_analytics()
    return render(request, "summarizer/settings.html", {
        "stats": analytics,
        "max_upload_mb": settings.MAX_UPLOAD_SIZE // (1024 * 1024),
        "max_workers": settings.MAX_WORKERS,
        "ocr_enabled": settings.OCR_ENABLED,
        "debug_mode": settings.DEBUG,
        "page_title": "Settings",
    })


# --- Global Search JSON API ---

def global_search(request):
    query = request.GET.get("q", "").strip()
    if len(query) < 2:
        return JsonResponse({"papers": [], "collections": []})

    papers = Paper.objects.filter(
        Q(title__icontains=query)
        | Q(authors__icontains=query)
        | Q(original_filename__icontains=query)
        | Q(summary__keywords__icontains=query)
    ).select_related("summary").distinct().order_by("-created_at")[:8]

    collections = Collection.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query)
    ).annotate(paper_count=Count("papers")).order_by("-updated_at")[:5]

    return JsonResponse({
        "papers": [
            {
                "id": str(paper.id),
                "title": paper.title,
                "authors": paper.authors or "Authors not specified",
                "status": paper.status,
                "url": reverse("summarizer:result", args=[paper.id]) if paper.status in ("DONE", "FAILED") else reverse("summarizer:processing", args=[paper.id]),
            }
            for paper in papers
        ],
        "collections": [
            {
                "id": str(col.id),
                "name": col.name,
                "paper_count": col.paper_count,
                "url": reverse("summarizer:collection_detail", args=[col.id]),
            }
            for col in collections
        ],
    })
