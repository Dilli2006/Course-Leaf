# Courseleaf · Ask a Python assignment

A local LangChain app for checking course requirements. A student can ask about one brief or search all four. Each supported answer includes a quotation, a link to the source and an expandable view of the retrieved passages.

[Demo script](docs/DEMO.md) · [Evaluation](docs/RESULTS.md) · [Plan](docs/PLAN.md)

![Courseleaf with the MIT Python problem sets](docs/screenshots/home.png)

## Reviewer walkthrough

1. Select the Hangman question and open [the highlighted quotation](docs/screenshots/highlight.png). Check the full PDF independently using the page link.
2. Choose **Ask a follow-up**, then ask “How many warnings do I get?” The app passes one earlier question and its source to retrieval and generation. A normal question starts independently. Change the source selector to leave the follow-up.
3. Start a new chat. Enter “When was PS5 due?” and choose **Compare retrieval**. The [live comparison](docs/screenshots/compare.png) searches three indexes without generating a model answer. Expand a configuration to inspect its four matches. The secondary indexes build on first use, which can take a minute. Only the 180-character index is used to generate answers.
4. Use **Export notes** to save a plain-text transcript with source references. **Copy answer** copies one turn. The [conversation](docs/screenshots/thread.png) lives only in the current tab. Reloading or starting a new chat clears the visible turns. The server’s bounded cache remains until eviction or restart.

The assignment requires a working LangChain pipeline, experiments, source references and both supported and unsupported examples. The comparison interface, highlighted source viewer, one-turn follow-ups and export are additional demonstration features.

## Why this problem?

A student implementing Hangman needs the initial number of guesses. A teammate working on a word game wants the scoring rule for a wildcard. Courseleaf finds the rules and opens the original PDF at the cited page.

[NotebookLM](https://support.google.com/notebooklm/answer/16164461) illustrates source-based Q&A with citations. I used the [LangChain retrieval guide](https://docs.langchain.com/oss/python/langchain/rag) to study how a retriever supplies context. This project uses a fixed retrieval and generation sequence so each step is easy to inspect.

## Start locally

You need Python 3.12, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/). Run these commands in the project folder with Ollama running. The first setup downloads weights and dependencies. No API key is needed.

```sh
ollama pull qwen3.5:4b
uv sync --locked
uv run --locked python -m uvicorn app:app --app-dir src --host 127.0.0.1 --port 8045
```

On the prepared Windows laptop, run `./start.ps1` in PowerShell instead. It uses the isolated environment under LocalAppData. Open [the reader](http://127.0.0.1:8045/) after startup. [API examples](http://127.0.0.1:8045/docs) are available locally. Allow extra time for a cold model start.

## Documents and privacy

The [source inventory](docs/SOURCES.md) links to four original MIT OpenCourseWare problem sets from [6.0001, Fall 2016](https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/pages/assignments/). They cover house hunting, Hangman, a word game and RSS feeds. Their historical due dates apply only to that course offering. This independent learning project has no affiliation with MIT.

- The four PDFs in [data](data/) are the entire library. No personal coursework or private assignment sheets are required. To download fresh copies, run `uv run python src/download.py` from the project root.
- Load text PDFs, UTF-8 Markdown or TXT files. A scanned PDF requires separate OCR. Restart after changing documents. Only the chosen folder is indexed. The server exposes those documents on localhost and has no login. Do not expose it to a public network. The project folder is inside OneDrive, so local files may sync through Windows.
- Inference uses Ollama on 127.0.0.1. The app needs no provider credentials. Generated answer logs stay in `.cache/` when running the evaluation.

## Project structure

| Directory | Contents |
| --- | --- |
| [src](src/) | LangChain pipeline, FastAPI server, document download and evaluation scripts |
| [static](static/) | Browser interface, styles and interactions |
| [data](data/) | Four public MIT OpenCourseWare PDFs |
| [tests](tests/) | Automated checks and ten evaluation questions |
| [docs](docs/) | Project plan, demo, sources, results and [screenshots](docs/screenshots/) |

## Architecture

```mermaid
flowchart TD
  A[PDF and text briefs] --> B[LangChain PyPDFLoader and TextLoader]
  B --> C[Normalize text and retain filename and page]
  C --> D[RecursiveCharacterTextSplitter]
  D --> E[BGE passage embeddings]
  E --> F[FAISS in memory]
  Q[Student question] --> G[BGE query embedding]
  G --> F
  F --> H[Top four passages with optional file filter]
  H --> I[ChatPromptTemplate]
  Q --> I
  I --> J[ChatOllama with Qwen 3.5 4B]
  J --> K[JSON parsing and quote checks]
  K --> L[Cited answer or no evidence]
```

## How it works

1. [engine.py](src/engine.py) loads the chosen files. It normalizes Unicode and whitespace. PDF page numbers start at one. Text sources use a filename and chunk ID.
2. The recursive splitter uses at most **180 characters** per chunk and **zero overlap**. Short chunks worked best for the seven targeted retrieval checks. The trade-off is that a rule can cross a boundary.
3. [BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) runs on the CPU through LangChain HuggingFaceEmbeddings. It represents each passage and query as a normalized vector of 384 numbers.
4. FAISS holds a flat vector index in memory. The LangChain wrapper associates each vector with its text and metadata. This small library needs no database server or persistent vector files. It rebuilds on startup.
5. A LangChain retriever returns up to four nearest passages by squared Euclidean distance. Normalized vectors give the same ranking as cosine similarity. An explicit dropdown selection limits results. A single problem code or title in the question can also select a file. For deadline questions the retriever promotes passages labeled Due. A question asking about a year missing from all four passages receives an immediate refusal.
6. The prompt passes the question and retrieved text to Qwen as JSON. The model must supply a list of claims, each with a passage ID and a supporting quote, or an empty list.
7. Python looks up the ID and checks the quoted text. It tolerates some Markdown emphasis. The server assigns the source and page. If no claim survives, the interface reports insufficient evidence. This verifies text occurrence, not whether every conclusion follows from it.

[app.py](src/app.py) serves the interface and caches 32 recent answers in memory. Repeated requests show a cached label. The [frontend](static/) displays retrieved text even for unanswered questions so a student can investigate.

## Fundamentals

**Why RAG?** A standalone model may have no access to a course handout and can invent a plausible deadline. Retrieval-augmented generation looks up relevant passages at question time so users can check the evidence.

**Why embeddings?** They turn text into a numeric representation for comparing related questions and passages even when wording varies. Similarity alone does not guarantee relevance.

**What is a vector database?** A system for storing and searching vectors with associated records. Here, LangChain combines FAISS, a similarity-search library, with an in-memory document store. The retriever uses this store to choose passages for the prompt.

**How does fine-tuning differ?** Fine-tuning changes a model’s weights through training. RAG changes the evidence provided to an existing model. Updating a handout here requires reindexing, with no retraining.

## Verification

```sh
uv run --locked pytest -q
uv run --locked python src/experiment.py
uv run --locked python src/evaluate.py
```

The evaluation command needs the running service. Start with a fresh server for uncached timing. See [test cases](tests/questions.json), [PDF citation](docs/screenshots/pdf.png), [retrieved context](docs/screenshots/passages.png) and [unsupported question](docs/screenshots/unknown.png).

Codex assisted with implementation, documentation and testing. The displayed responses are generated from the course materials. See [credits and source links](docs/SOURCES.md).
