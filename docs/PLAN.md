# Courseleaf project plan

**Goal** Help students check programming assignment rules in real course handouts without reading every page.

1. Download four public MIT OpenCourseWare Python problem sets. Retain their page numbers and document their provenance.
2. Load the PDFs through LangChain and normalize PDF extraction artifacts.
3. Compare 180/0, 480/80 and 900/140 character chunking settings using the same seven reference questions.
4. Index BGE embeddings with FAISS. Pass four matches to a local Qwen model and check the returned quotations.
5. Build a mobile-friendly reader with source links, a document selector and a passage inspector.
6. Evaluate seven supported questions and three outside the evidence. Record failures, save screenshots and prepare a short walkthrough.

No personal assignment files, API credentials or external deployment are required.
