from django.contrib import admin
from .models import Collection, Paper, Section, Summary, SummarySentence

admin.site.register(Paper)
admin.site.register(Section)
admin.site.register(Summary)
admin.site.register(SummarySentence)
admin.site.register(Collection)
