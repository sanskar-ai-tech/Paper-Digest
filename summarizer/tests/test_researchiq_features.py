import pytest
from django.urls import reverse

from summarizer.models import Collection, Paper, Summary


@pytest.mark.django_db
def test_upload_page_renders_dedicated_studio(client):
    response = client.get(reverse("summarizer:upload"))
    assert response.status_code == 200
    assert b"Analyze a New Research Paper" in response.content
    assert b'id="drop-area"' in response.content


@pytest.mark.django_db
def test_collections_full_crud_and_paper_membership(client):
    paper = Paper.objects.create(
        title="Transformers Survey",
        authors="Jane Doe",
        original_filename="transformers.pdf",
        status="DONE",
    )

    # Create
    create_resp = client.post(
        reverse("summarizer:collection_create"),
        {"name": "NLP Reading List", "description": "Core papers", "color": "violet"},
    )
    assert create_resp.status_code == 302
    col = Collection.objects.get(name="NLP Reading List")

    # Detail
    detail_resp = client.get(reverse("summarizer:collection_detail", args=[col.id]))
    assert detail_resp.status_code == 200
    assert b"NLP Reading List" in detail_resp.content

    # Add paper
    add_resp = client.post(
        reverse("summarizer:collection_add_paper", args=[col.id]),
        {"paper_id": str(paper.id)},
    )
    assert add_resp.status_code == 302
    assert col.papers.filter(id=paper.id).exists()

    # Update
    upd_resp = client.post(
        reverse("summarizer:collection_update", args=[col.id]),
        {"name": "Updated NLP List", "description": "Updated", "color": "blue"},
    )
    assert upd_resp.status_code == 302
    col.refresh_from_db()
    assert col.name == "Updated NLP List"
    assert col.color == "blue"

    # Remove paper
    rem_resp = client.post(
        reverse("summarizer:collection_remove_paper", args=[col.id, paper.id]),
    )
    assert rem_resp.status_code == 302
    assert not col.papers.filter(id=paper.id).exists()

    # Delete
    del_resp = client.post(reverse("summarizer:collection_delete", args=[col.id]))
    assert del_resp.status_code == 302
    assert not Collection.objects.filter(id=col.id).exists()


@pytest.mark.django_db
def test_compare_papers_computes_real_keyword_overlap(client):
    p1 = Paper.objects.create(title="Paper Alpha", original_filename="a.pdf", status="DONE", page_count=10, word_count=3000)
    Summary.objects.create(
        paper=p1,
        tldr="Alpha summary.",
        problem="Alpha problem.",
        method="Alpha method.",
        dataset_setup="Dataset A.",
        results="90% acc.",
        limitations="Small scale.",
        conclusion="Works well.",
        keywords=["attention", "transformer", "nlp"],
        summary_length_setting="MEDIUM",
    )
    p2 = Paper.objects.create(title="Paper Beta", original_filename="b.pdf", status="DONE", page_count=12, word_count=4200)
    Summary.objects.create(
        paper=p2,
        tldr="Beta summary.",
        problem="Beta problem.",
        method="Beta method.",
        dataset_setup="Dataset B.",
        results="92% acc.",
        limitations="Slow training.",
        conclusion="Strong baseline.",
        keywords=["transformer", "vision", "nlp"],
        summary_length_setting="DETAILED",
    )

    response = client.get(
        reverse("summarizer:compare"),
        {"papers": f"{p1.id},{p2.id}"},
    )
    html = response.content.decode()
    assert response.status_code == 200
    assert "Paper Alpha" in html
    assert "Paper Beta" in html
    assert "50%" in html  # 2 shared (nlp, transformer) / 4 union = 50%
    assert "Alpha problem." in html
    assert "Beta method." in html


@pytest.mark.django_db
def test_activity_settings_and_global_search(client):
    paper = Paper.objects.create(
        title="Graph Attention Networks",
        authors="Petar Researcher",
        original_filename="gat.pdf",
        status="DONE",
    )
    Summary.objects.create(
        paper=paper,
        tldr="GAT summary.",
        problem="",
        method="",
        dataset_setup="",
        results="",
        limitations="",
        conclusion="",
        keywords=["graph attention", "neural network"],
        summary_length_setting="SHORT",
    )

    assert client.get(reverse("summarizer:activity")).status_code == 200
    assert client.get(reverse("summarizer:activity"), {"type": "summary"}).status_code == 200
    assert client.get(reverse("summarizer:settings")).status_code == 200
    assert client.get(reverse("summarizer:history"), {"view": "grid"}).status_code == 200

    search_resp = client.get(reverse("summarizer:global_search"), {"q": "Graph"})
    assert search_resp.status_code == 200
    data = search_resp.json()
    assert any(item["title"] == "Graph Attention Networks" for item in data["papers"])
