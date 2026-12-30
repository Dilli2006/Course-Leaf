"""Temporary, single-user documents. File names are labels, never filesystem paths."""

import re
import unicodedata
from io import BytesIO

from fastapi import HTTPException, Request
from langchain_core.documents import Document
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 200_000


def validate_request(request: Request, name: str):
    if request.headers.get("x-courseleaf") != "library":
        raise HTTPException(403, "Use the local library controls.")
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Use the local library controls.")
    if (
        len(name) > 120
        or not re.fullmatch(r"[\w()\[\] +,.-]+\.(pdf|txt|md)", name, re.IGNORECASE)
        or name.startswith((".", " "))
        or ".." in name
    ):
        raise HTTPException(422, "Use a simple PDF, TXT or MD filename up to 120 characters.")


async def read_body(request):
    data = bytearray()
    async for block in request.stream():
        if len(data) + len(block) > MAX_BYTES:
            raise HTTPException(413, "Choose a file up to 5 MB.")
        data.extend(block)
    return bytes(data)


def parse(name, data):
    try:
        if name.lower().endswith(".pdf"):
            if not data.startswith(b"%PDF-"):
                raise ValueError
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise HTTPException(422, "Unlock the PDF before uploading.")
            if len(reader.pages) > 100:
                raise HTTPException(413, "Choose a PDF up to 100 pages.")
            pages = ((i, page.extract_text()) for i, page in enumerate(reader.pages, 1))
        else:
            text = data.decode("utf-8-sig")
            if "\x00" in text or data.startswith(b"%PDF-"):
                raise ValueError
            pages = [(None, text)]
        docs = []
        count = 0
        for number, text in pages:
            text = unicodedata.normalize("NFKC", text).replace("\u200b", "").replace("\u00ad", "")
            text = " ".join(text.split())
            count += len(text)
            if count > MAX_TEXT:
                raise HTTPException(413, "Choose a shorter document (200,000 characters max).")
            if text:
                docs.append(Document(page_content=text, metadata={"source": name, "page": number}))
        if not docs:
            raise HTTPException(422, "No text found. Run OCR first for scanned PDFs.")
        return docs
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - hide parser and index internals from clients
        raise HTTPException(
            422, "Cannot read this file. Try a text PDF or UTF-8 document."
        ) from None
