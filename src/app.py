"""Local Q&A interface. Only expose documents in the selected folder."""

import threading
import time
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

import uploads
from engine import (
    DATA,
    OVERLAP,
    ROOT,
    SIZE,
    answer,
    build_index,
    load_documents,
    overview_context,
    retrieve,
)

lock = threading.Lock()


@asynccontextmanager
async def startup(app):
    replace_library(load_documents(), {})
    yield
    ask_cached.cache_clear()
    app.state.documents = []


def replace_library(pages, files, previous=None):
    # Build before publishing changes so a failed import leaves existing answers usable.
    index = build_index(pages, SIZE, OVERLAP, previous)
    app.state.uploads = files
    app.state.files = sorted({d.metadata["source"] for d in pages})
    app.state.pages = {
        name: sum(d.metadata["source"] == name for d in pages) for name in app.state.files
    }
    app.state.documents = pages
    app.state.text = {(p.metadata["source"], p.metadata["page"]): p.page_content for p in pages}
    app.state.index = index
    app.state.indexes = {(SIZE, OVERLAP): app.state.index}
    ask_cached.cache_clear()


app = FastAPI(title="Courseleaf · Python Assignment Reader", lifespan=startup)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")


@app.get("/library")
def library():
    with lock:
        return snapshot()


def snapshot():
    return {
        "files": app.state.files,
        "uploads": list(app.state.uploads),
        "pages": app.state.pages,
        "chunks": app.state.index.index.ntotal,
        "size": SIZE,
        "overlap": OVERLAP,
    }


@app.middleware("http")
async def local_only(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def change_library(name, data=None):
    with lock:
        files = app.state.uploads.copy()
        pages = app.state.documents
        if data is None:
            if name not in files:
                raise HTTPException(404, "Only uploaded files can be removed.")
            del files[name]
            pages = [d for d in pages if d.metadata["source"] != name]
        else:
            if any(name.casefold() == f.casefold() for f in app.state.files):
                raise HTTPException(409, "This name is already in the library. Rename the file.")
            if len(files) >= 5:
                raise HTTPException(409, "Remove an upload first (five files max).")
            docs = uploads.parse(name, data)
            files[name] = data
            pages = pages + docs
            if sum(len(d.page_content) for d in pages if d.metadata["source"] in files) > 300_000:
                raise HTTPException(413, "Library full. Remove an upload or choose a shorter file.")
        try:
            replace_library(pages, files, app.state.index)
        except Exception:  # noqa: BLE001 - hide parser and index internals from clients
            raise HTTPException(503, "Indexing failed. Your library is unchanged.") from None
        return snapshot()


@app.put("/uploads")
async def upload(request: Request, name: str):
    uploads.validate_request(request, name)
    data = await uploads.read_body(request)
    return await run_in_threadpool(change_library, name, data)


@app.delete("/uploads")
def remove_upload(request: Request, name: str):
    uploads.validate_request(request, name)
    return change_library(name)


@app.get("/source/{name}")
def source(name: str):
    with lock:
        if name not in app.state.files:
            raise HTTPException(404)
        if name in app.state.uploads:
            return Response(
                app.state.uploads[name],
                media_type=("application/pdf" if name.lower().endswith(".pdf") else "text/plain"),
            )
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
    rows = []
    with lock:
        q, previous = request.resolve(app.state.files)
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
    hits = overview_context(question, selected, app.state.documents, hits)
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
    with lock:
        q, previous = request.resolve(app.state.files)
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
