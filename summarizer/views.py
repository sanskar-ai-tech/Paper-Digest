from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from pathlib import Path

from .background import submit_paper
from .forms import PaperUploadForm
from .models import Paper
from .exports import download_summary

def home(request):
    return render(request, "summarizer/home.html", {"form": PaperUploadForm()})

def upload(request):
    if request.method != "POST":
        return redirect("summarizer:home")
    form = PaperUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, str(error))
        return render(request, "summarizer/home.html", {"form": form}, status=400)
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
    return render(request, "summarizer/processing.html", {"paper": paper})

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
        return render(request, "summarizer/detail.html", {"paper": paper}, status=200)
    if not hasattr(paper, "summary"):
        return redirect("summarizer:processing", paper_id=paper.id)
    return render(request, "summarizer/result.html", {"paper": paper, "summary": paper.summary})

def history(request):
    papers = Paper.objects.all().select_related("summary")
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    if query:
        papers = papers.filter(title__icontains=query)
    if status_filter:
        papers = papers.filter(status=status_filter)
    sort = request.GET.get("sort", "newest")
    papers = papers.order_by("created_at" if sort == "oldest" else "-created_at")
    paginator = Paginator(papers, 10)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "summarizer/history.html", {"page_obj": page, "query": query,
                                                        "status_filter": status_filter, "sort": sort})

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
