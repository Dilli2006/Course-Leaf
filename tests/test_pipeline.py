import pytest
from langchain_core.documents import Document

from engine import load_documents, original_quote, retrieve, verify


def test_loader(tmp_path):
    (tmp_path / "test.txt").write_text("  check   this \n rule ", encoding="utf8")
    (tmp_path / "hidden.env").write_text("ignore me")
    docs = load_documents(tmp_path)
    assert len(docs) == 1
    assert docs[0].page_content == "check this rule"
    assert docs[0].metadata == {"source": "test.txt", "page": None}


def test_unreadable_corpus(tmp_path):
    with pytest.raises(ValueError):
        load_documents(tmp_path)


def test_citation():
    doc = Document(
        page_content="Use two MCP tools.", metadata={"source": "a.pdf", "page": 5, "id": 3}
    )
    row = {"id": 3, "text": "Use two tools.", "quote": "two MCP tools", "page": 77}
    assert verify({"claims": [row]}, [doc])[0]["page"] == 5
    assert verify({"claims": [dict(row, id=7)]}, [doc]) == []
    assert verify({"claims": [dict(row, quote="five MCP tools")]}, [doc]) == []
    assert verify({"claims": []}, [doc]) == []


def test_markdown_quote():
    assert (
        original_quote("Deadline: 23 December 2026", "**Deadline:** 23 December 2026")
        == "Deadline:** 23 December 2026"
    )
    assert not original_quote("Deadline: 29 December 2026", "**Deadline:** 23 December 2026")


def test_filter():
    class Index:
        class index:
            ntotal = 5

        def as_retriever(self, search_kwargs):
            self.args = search_kwargs
            return self

        def invoke(self, q):
            return self.args

    assert retrieve(Index(), "Which date?", "a.md")["filter"] == {"source": "a.md"}
