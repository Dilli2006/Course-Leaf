"""Local Q&A interface. Only expose documents in the selected folder."""

import threading
import time
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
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
    app.state.index = build_index(pages)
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


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=420)
    source: str | None = None


@lru_cache(maxsize=32)
def ask_cached(index, question, selected):
    hits = retrieve(index, question, selected)
    result = answer(question, hits)
    result["passages"] = [{"content": d.page_content, **d.metadata} for d in hits]
    return result


@app.post("/ask")
def ask(request: Question):
    q = request.question.strip()
    if len(q) < 2 or (request.source and request.source not in app.state.files):
        raise HTTPException(422, "Enter a question and select a listed document.")
    with lock:
        start = time.monotonic()
        count = ask_cached.cache_info().hits
        try:
            result = ask_cached(app.state.index, q, request.source)
        except Exception:  # noqa: BLE001 - never expose model or filesystem exceptions to browser clients
            raise HTTPException(
                503, "Local model unavailable or invalid JSON. Check Ollama and retry."
            ) from None
        return {
            **result,
            "cached": ask_cached.cache_info().hits > count,
            "seconds": round(time.monotonic() - start, 2),
        }
