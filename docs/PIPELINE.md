# Course Leaf · LangChain pipeline

## Why this problem?

A student implementing Hangman needs the initial number of guesses. A teammate working on a word game wants the scoring rule for a wildcard. Courseleaf finds the rules and opens the original PDF at the cited page.

[NotebookLM](https://support.google.com/notebooklm/answer/16164461) illustrates source-based Q&A with citations. I used the [LangChain retrieval guide](https://docs.langchain.com/oss/python/langchain/rag) to study how a retriever supplies context. This project uses a fixed retrieval and generation sequence so each step is easy to inspect.

## How it works

1. [engine.py](../src/engine.py) loads the chosen files. It normalizes Unicode and whitespace. PDF page numbers start at one. Text sources use a filename and chunk ID.
2. The recursive splitter uses at most **180 characters** per chunk and **zero overlap**. Short chunks worked best for the seven targeted retrieval checks. The trade-off is that a rule can cross a boundary.
3. [BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) runs on the CPU through LangChain HuggingFaceEmbeddings. It represents each passage and query as a normalized vector of 384 numbers.
4. FAISS holds a flat vector index in memory. The LangChain wrapper associates each vector with its text and metadata. This small library needs no database server or persistent vector files. It rebuilds on startup.
5. A LangChain retriever returns up to four nearest passages by squared Euclidean distance. Normalized vectors give the same ranking as cosine similarity. An explicit dropdown selection limits results. A single problem code or title in the question can also select a file. For deadline questions the retriever promotes passages labeled Due. For overview requests with a document explicitly selected, the answer step also reads up to 600 characters from each of its first three text pages. This helps when a cover page precedes the introduction. It does not summarize every page. Compare retrieval shows the original vector matches. Inspect passages shows the evidence actually used for the answer. A requested year missing from the evidence triggers an immediate refusal.
6. The prompt passes the question and retrieved text to Qwen as JSON. The model must supply a list of claims, each with a passage ID and a supporting quote, or an empty list.
7. Python looks up the ID and checks the quoted text. It tolerates some Markdown emphasis. The server assigns the source and page. If no claim survives, the interface reports insufficient evidence. This verifies text occurrence, not whether every conclusion follows from it.

[app.py](../src/app.py) serves the interface and caches 32 recent answers in memory. Repeated requests show a cached label. The [frontend](../static/) displays retrieved text even for unanswered questions so a student can investigate.

## Fundamentals

**Why RAG?** A standalone model may have no access to a course handout and can invent a plausible deadline. Retrieval-augmented generation looks up relevant passages at question time so users can check the evidence.

**Why embeddings?** They turn text into a numeric representation for comparing related questions and passages even when wording varies. Similarity alone does not guarantee relevance.

**What is a vector database?** A system for storing and searching vectors with associated records. Here, LangChain combines FAISS, a similarity-search library, with an in-memory document store. The retriever uses this store to choose passages for the prompt.

**How does fine-tuning differ?** Fine-tuning changes a model’s weights through training. RAG changes the evidence provided to an existing model. Updating a handout here requires reindexing, with no retraining.
