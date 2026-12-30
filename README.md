# <img src="docs/logo.svg" width="32" alt=""> Course Leaf

Ask a question about a Python assignment and check the answer on the original PDF page. Course Leaf runs locally and searches four MIT OpenCourseWare problem sets from Fall 2016.

> **How many guesses do players start with in Hangman?**
>
> Players start with **6 guesses** in Hangman. [Problem Set 2, page 4](data/PS2%20-%20Hangman.pdf#page=4) · [See the highlighted quote](docs/screenshots/highlight.png)

[Three-minute demo](docs/DEMO.md) · [How retrieval works](docs/PIPELINE.md) · [Test results](docs/RESULTS.md) · [Source documents](docs/SOURCES.md)

## Run locally

Install [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/), Python 3.12 and [Ollama](https://ollama.com/). Start Ollama, then run the following commands.

```sh
git clone https://github.com/Dilli2006/Course-Leaf.git
cd Course-Leaf
ollama pull qwen3.5:4b
uv sync --locked
uv run --locked python -m uvicorn app:app --app-dir src --host 127.0.0.1 --port 8045
```

Open [Course Leaf](http://127.0.0.1:8045/) once startup finishes. The first run downloads model weights and builds the search index. No API key is required.

![Course Leaf with the document upload area and search controls](docs/screenshots/library.png)

## Ask about your own document

1. Click **Upload or drop a file** or drag one trusted PDF, TXT or Markdown file onto the upload area. Wait for **Ready**.
2. The app selects your file automatically. Try “What is this document about?” or ask a specific question, then check the cited passage. Choose **All documents** to search the combined library.
3. Use **Remove** to discard an upload and clear the current tab’s chat. Other open tabs may still show earlier conversations until refreshed.

Uploads are temporary. The local server keeps them in memory across page refreshes and drops them on shutdown. Anyone with access to the same local service can read them. Exported notes and copies you download remain on your device.

Each file can contain up to 5 MB, 100 PDF pages and 200,000 extracted characters. Up to five uploads can share 300,000 characters. Use searchable, unlocked PDFs or UTF-8 text. Scans need OCR first. The app reuses unchanged passage vectors and clears previous answer and comparison caches when you modify the library.

## Try it

| Action | What to check |
| --- | --- |
| Ask the Hangman question above and select **See highlighted passage**. | Open page 4 and check the rule in context. |
| Select **Ask a follow-up** and ask “How many warnings do I get?” | The previous question and source carry over for one turn. Look for three warnings on page 8. |
| Start a new chat, type “When was PS5 due?” and select **Compare retrieval**. | Inspect the [four matches for each chunk size](docs/screenshots/compare.png) before generating an answer. The extra indexes build on first use. |
| Ask “What is the Wi-Fi password for the student lounge?” | The [example response](docs/screenshots/unknown.png) reports insufficient evidence. |

**Export notes** saves the conversation with page references. Reloading clears the visible chat. The server keeps up to 32 recent answers in memory.

## How the answers are built

A standalone language model can guess a plausible assignment rule. Retrieval-augmented generation (RAG) gives the model passages from the handouts at question time. You can inspect those passages and verify the answer yourself.

```mermaid
flowchart TD
    A[Four PDFs · 42 pages] --> B[LangChain loaders · keep filename and page]
    B --> C[Split into 434 passages]
    C --> D[BGE embeddings · 384 dimensions]
    D --> E[FAISS index in memory]
    Q[Question] --> F[BGE query embedding]
    F --> E
    E --> G[Retrieve up to four passages]
    G --> S[Add opening excerpts for selected document overviews]
    S --> H[LangChain prompt]
    Q --> H
    H --> I[Qwen 3.5 4B via Ollama]
    I --> J{Quote found in cited passage?}
    J -->|Yes| K[Answer with source and page]
    J -->|No| L[Insufficient evidence]
```

The [pipeline guide](docs/PIPELINE.md) explains embedding similarity, source filters, deadline handling, quote checks and how RAG differs from fine-tuning. A matching quote confirms that the text exists. Readers still need to check whether it supports the conclusion.

## What the tests showed

The **180-character chunks with zero overlap** retrieved the expected phrase from the correct document for **7 of 7** lookup questions. The 480/80 and 900/140 configurations each found 6 of 7. Both missed the PS5 deadline.

The final app passed seven answer checks and three checks for missing information. These ten examples guided development. [Read the failures and limitations](docs/RESULTS.md) before generalizing the results.

Run these checks in a second terminal from the project directory. The last command needs the running app.

```sh
uv run --locked pytest -q
uv run --locked python src/experiment.py
uv run --locked python src/evaluate.py
```

## Project files

| Path | Contents |
| --- | --- |
| [src/uploads.py](src/uploads.py) | File limits, validation and in-memory text extraction |
| [src/engine.py](src/engine.py) | Document loading, retrieval, prompt and quotation checks |
| [src/app.py](src/app.py) · [static/](static/) | FastAPI routes and browser interface |
| [data/](data/) · [tests/](tests/questions.json) | Public handouts and ten evaluation questions |
| [docs/](docs/) | [Plan](docs/PLAN.md), walkthrough, results and [screenshots](docs/screenshots/) |

> [!NOTE]
> This is a single-user coursework demo with no login. Keep it on localhost. Files in `data/` are accessible through the app. Manual changes in the bundled data folder require a restart. Use the upload control for temporary files.

The [MIT OpenCourseWare materials](docs/SOURCES.md) have their own terms and credits. Dates in the handouts apply to Fall 2016. This independent student project has no MIT affiliation. No separate code license has been declared. Codex assisted with implementation, testing and documentation.
