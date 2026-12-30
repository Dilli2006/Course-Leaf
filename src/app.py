"""Local Q&A interface. Only expose documents in the selected folder."""

import threading
import time
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from engine import DATA, OVERLAP, ROOT, SIZE, answer, build_index, load_documents, retrieve

lock = threading.Lock()


@asynccontextmanager
async def startup(app):
    pages = load_documents()
    app.state.files = sorted({d.metadata["source"] for d in pages})
    app.state.pages = {
        name: sum(d.metadata["source"] == name for d in pages) for name in app.state.files
    }
    app.state.documents = pages
    app.state.text = {(p.metadata["source"], p.metadata["page"]): p.page_content for p in pages}
    app.state.index = build_index(pages)
    app.state.indexes = {(SIZE, OVERLAP): app.state.index}
    yield


app = FastAPI(title="Courseleaf · Python Assignment Reader", lifespan=startup)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")


@app.get("/library")
def library():
    return {
        "files": app.state.files,
        "pages": app.state.pages,
        "chunks": app.state.index.index.ntotal,
        "size": SIZE,
        "overlap": OVERLAP,
    }


@app.get("/source/{name}")
def source(name: str):
    if name not in app.state.files:
        raise HTTPException(404)
    return FileResponse(
        DATA / name,
        media_type="application/pdf" if name.endswith(".pdf") else "text/plain",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@app.get("/page")
def page(source: str, number: int = Query(ge=1)):
    text = app.state.text.get((source, number))
    if text is None:
        raise HTTPException(404, "This page is not indexed.")
    return {"text": text}


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=2, max_length=420)
    source: str | None = Field(default=None, max_length=180)
    previous: str | None = Field(default=None, max_length=420)

    def resolve(self, files):
        q = self.question.strip()
        if len(q) < 2 or (self.source is not None and self.source not in files):
            raise HTTPException(422, "Enter a question and select a listed document.")
        previous = (self.previous or "").strip()
        if previous and not self.source:
            raise HTTPException(422, "Choose a document for the follow-up.")
        return q, previous


def evidence(hits):
    return [{"content": d.page_content, **d.metadata} for d in hits]


def search_text(q, previous):
    return f"{q} (previous question: {previous})" if previous else q


@app.post("/compare")
def compare(request: Question):
    """Compare the three real retrieval configurations without calling Qwen."""
    q, previous = request.resolve(app.state.files)
    rows = []
    with lock:
        for size, overlap in [(180, 0), (480, 80), (900, 140)]:
            key = (size, overlap)
            if key not in app.state.indexes:
                app.state.indexes[key] = build_index(app.state.documents, size, overlap)
            index = app.state.indexes[key]
            hits = retrieve(index, search_text(q, previous), request.source)
            rows.append(
                {
                    "size": size,
                    "overlap": overlap,
                    "count": index.index.ntotal,
                    "passages": evidence(hits),
                }
            )
    return {"runs": rows}


@lru_cache(maxsize=32)
def ask_cached(index, question, selected, previous):
    hits = retrieve(index, search_text(question, previous), selected)
    prompt = question
    if previous:
        prompt = (
            f"Earlier question for context only: {previous}\nAnswer only this follow-up: {question}"
        )
    result = answer(prompt, hits)
    result["passages"] = evidence(hits)
    return result


@app.post("/ask")
def ask(request: Question):
    q, previous = request.resolve(app.state.files)
    with lock:
        start = time.monotonic()
        count = ask_cached.cache_info().hits
        try:
            result = ask_cached(app.state.index, q, request.source, previous)
        except Exception:  # noqa: BLE001 - never expose model or filesystem exceptions to browser clients
            raise HTTPException(
                503, "Local model unavailable or invalid JSON. Check Ollama and retry."
            ) from None
        return {
            **result,
            "cached": ask_cached.cache_info().hits > count,
            "seconds": round(time.monotonic() - start, 2),
        }
