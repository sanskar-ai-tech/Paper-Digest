from pathlib import PurePath

from django.db import migrations


def use_original_filename_for_placeholder_titles(apps, schema_editor):
    Paper = apps.get_model("summarizer", "Paper")
    database = schema_editor.connection.alias
    papers = Paper.objects.using(database).filter(title="Untitled research paper")
    for paper in papers.iterator():
        filename = PurePath(paper.original_filename.replace("\\", "/")).stem
        if filename:
            paper.title = filename
            paper.save(using=database, update_fields=["title"])


class Migration(migrations.Migration):

    dependencies = [
        ("summarizer", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            use_original_filename_for_placeholder_titles,
            migrations.RunPython.noop,
        ),
    ]
