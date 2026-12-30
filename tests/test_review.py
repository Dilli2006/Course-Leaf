from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document

import app


@pytest.fixture
def client(monkeypatch):
    page = Document(
        page_content="Users start with 6 guesses.",
        metadata={"source": "PS2.pdf", "page": 4, "id": 1},
    )
    monkeypatch.setattr(app, "load_documents", lambda: [page])

    class Index:
        index = SimpleNamespace(ntotal=1)

    monkeypatch.setattr(app, "build_index", lambda *_: Index())
    monkeypatch.setattr(app, "retrieve", lambda *_: [page])
    monkeypatch.setattr(
        app, "answer", lambda question, _: {"answer": question, "claims": [], "model": "fixture"}
    )
    with TestClient(app.app) as http:
        yield http


def test_source_boundaries(client):
    assert (
        client.get("/page", params={"source": "PS2.pdf", "number": 4})
        .json()["text"]
        .startswith("Users")
    )
    assert client.get("/page", params={"source": "../README.md", "number": 4}).status_code == 404
    assert client.get("/page", params={"source": "PS2.pdf", "number": 5}).status_code == 404


def test_linked_question_cache(client):
    payload = {
        "question": "What about warnings?",
        "previous": "What are the rules?",
        "source": "PS2.pdf",
    }
    first = client.post("/ask", json=payload).json()
    assert not first["cached"] and payload["previous"] in first["answer"]
    assert client.post("/ask", json=payload).json()["cached"]
    payload["previous"] = "Which game?"
    assert not client.post("/ask", json=payload).json()["cached"]


def test_compare_without_generation(client, monkeypatch):
    monkeypatch.setattr(app, "answer", lambda *_: pytest.fail("Unexpected generation"))
    data = client.post("/compare", json={"question": "What are the rules?"}).json()
    assert [(r["size"], r["overlap"]) for r in data["runs"]] == [(180, 0), (480, 80), (900, 140)]
    assert all(r["passages"][0]["page"] == 4 for r in data["runs"])


@pytest.mark.parametrize("route", ["/ask", "/compare"])
def test_invalid_context(client, route):
    for payload in [
        {"question": "  "},
        {"question": "When?", "previous": "PS2"},
        {"question": "When?", "source": "file.txt"},
        {"question": "X" * 421},
    ]:
        assert client.post(route, json=payload).status_code == 422


HEADERS = {"x-courseleaf": "library"}


def test_upload_lifecycle(client):
    payload = {"question": "Where?", "source": "notes.md"}
    url = "/uploads?name=notes.md"
    assert client.post("/ask", json=payload).status_code == 422
    assert client.put(url, content=b"Room 101", headers=HEADERS).json()["uploads"] == ["notes.md"]
    assert client.get("/source/notes.md").text == "Room 101"
    assert client.put(url, content=b"Other", headers=HEADERS).status_code == 409
    assert client.post("/ask", json=payload).status_code == 200
    assert client.delete(url, headers=HEADERS).json()["uploads"] == []
    assert client.get("/source/notes.md").status_code == 404
    assert client.post("/ask", json=payload).status_code == 422
    assert client.delete("/uploads?name=PS2.pdf", headers=HEADERS).status_code == 404


def test_upload_validation(client, monkeypatch):
    url = "/uploads?name=notes.txt"
    assert client.put(url, content=b"hello").status_code == 403
    assert (
        client.put(
            url, content=b"test", headers={**HEADERS, "Origin": "https://example.org"}
        ).status_code
        == 403
    )
    for name, content in [
        ("../demo.txt", b"no"),
        ("bad.pdf", b"invalid"),
        ("bad.html", b"hello"),
        ("empty.txt", b" "),
        ("bad.md", b"\xff"),
    ]:
        assert (
            client.put(
                "/uploads", params={"name": name}, content=content, headers=HEADERS
            ).status_code
            == 422
        )
    monkeypatch.setattr(app.uploads, "MAX_BYTES", 4)
    assert client.put(url, content=b"12345", headers=HEADERS).status_code == 413

    def fail(*args):
        raise ValueError

    monkeypatch.setattr(app, "build_index", fail)
    assert client.put(url, content=b"test", headers=HEADERS).status_code == 503
    assert client.get("/library").json()["files"] == ["PS2.pdf"]
