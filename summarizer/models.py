import uuid
from django.db import models
from .constants import PAPER_STATUSES, SUMMARY_LENGTHS

class Paper(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500, default="Untitled research paper")
    authors = models.TextField(blank=True, default="")
    publication_year = models.PositiveIntegerField(null=True, blank=True)
    original_filename = models.CharField(max_length=255)
    pdf_file = models.FileField(upload_to="papers/")
    raw_text = models.TextField(blank=True, default="")
    page_count = models.PositiveIntegerField(default=0)
    word_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=PAPER_STATUSES, default="PENDING", db_index=True)
    progress_percent = models.PositiveIntegerField(default=0)
    current_step = models.CharField(max_length=255, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return self.title

class Section(models.Model):
    paper = models.ForeignKey(Paper, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField()
    text = models.TextField()
    word_count = models.PositiveIntegerField(default=0)
    original_heading = models.CharField(max_length=255, blank=True, default="")
    source_start = models.PositiveIntegerField(null=True, blank=True)
    class Meta:
        ordering = ["order"]
        unique_together = ("paper", "order")
    def __str__(self):
        return f"{self.name}: {self.order}"

class Summary(models.Model):
    paper = models.OneToOneField(Paper, on_delete=models.CASCADE, related_name="summary")
    tldr = models.TextField()
    problem = models.TextField()
    method = models.TextField()
    dataset_setup = models.TextField()
    results = models.TextField()
    limitations = models.TextField()
    conclusion = models.TextField()
    keywords = models.JSONField(default=list)
    rouge_1 = models.JSONField(null=True, blank=True)
    rouge_2 = models.JSONField(null=True, blank=True)
    rouge_l = models.JSONField(null=True, blank=True)
    processing_time = models.FloatField(default=0)
    summary_length_setting = models.CharField(max_length=12, choices=SUMMARY_LENGTHS)
    created_at = models.DateTimeField(auto_now_add=True)

class SummarySentence(models.Model):
    summary = models.ForeignKey(Summary, on_delete=models.CASCADE, related_name="sentences")
    section_name = models.CharField(max_length=100)
    sentence_text = models.TextField()
    score = models.FloatField(default=0)
    rank = models.PositiveIntegerField()
    original_position = models.PositiveIntegerField()
    page_number = models.PositiveIntegerField(null=True, blank=True)
    char_start = models.PositiveIntegerField(null=True, blank=True)
    char_end = models.PositiveIntegerField(null=True, blank=True)

class Collection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    color = models.CharField(max_length=24, default="violet")
    papers = models.ManyToManyField(Paper, blank=True, related_name="collections")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "name"]

    def __str__(self):
        return self.name
