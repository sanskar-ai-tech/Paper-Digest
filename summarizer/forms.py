import os
import re
from django import forms
from django.conf import settings
from .models import Paper
from .constants import SUMMARY_LENGTHS

class PaperUploadForm(forms.ModelForm):
    summary_length = forms.ChoiceField(choices=SUMMARY_LENGTHS)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pdf_file"].widget.attrs.update({
            "class": "visually-hidden",
            "tabindex": "-1",
            "data-max-upload-size": str(settings.MAX_UPLOAD_SIZE),
        })
        self.fields["summary_length"].widget.attrs["class"] = "form-select"

    class Meta:
        model = Paper
        fields = ["pdf_file"]

    def clean_pdf_file(self):
        uploaded = self.cleaned_data["pdf_file"]
        if not uploaded:
            raise forms.ValidationError("Please choose a PDF file.")
        if uploaded.size <= 0:
            raise forms.ValidationError("The PDF file is empty.")
        if uploaded.size > settings.MAX_UPLOAD_SIZE:
            raise forms.ValidationError("The PDF exceeds the 25 MB upload limit.")
        filename = os.path.basename(uploaded.name)
        if not filename.lower().endswith(".pdf") or not re.search(r"^[\w .\-\(\)]+$", filename):
            raise forms.ValidationError("Upload a valid PDF filename.")
        uploaded.seek(0)
        header = uploaded.read(5)
        uploaded.seek(0)
        if header != b"%PDF-":
            raise forms.ValidationError("The file signature is not a valid PDF.")
        return uploaded
