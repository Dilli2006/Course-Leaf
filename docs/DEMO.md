# Courseleaf demo · three minutes

Open [Courseleaf](http://127.0.0.1:8045/) before your turn. If it is closed, run `./start.ps1` in PowerShell from Assignment 4. Wait for startup and leave the terminal open. Keep the [answer screenshot](screenshots/answer.png) available in case of a cold start.

## 0:00–0:25 · The problem

“Imagine I’m writing a Hangman game and I’ve forgotten how many guesses to give the player. I could skim a 13-page PDF or ask a chatbot that might guess. My project, Courseleaf, finds the actual rule and shows me its page. I used Codex to help implement this with LangChain.”

## 0:25–1:05 · How the data gets in

“I downloaded four public Python problem sets from MIT OpenCourseWare. They cover 42 pages. LangChain reads each PDF and keeps the original page number. I tested three ways to break the text into smaller passages. Short chunks of 180 characters worked best on my seven lookup questions. That gave me 434 searchable passages.”

## 1:05–1:40 · How an answer gets out

“BGE turns each passage into 384 numbers, called an embedding. I store those in a FAISS index in memory. When I ask a question, I embed the question the same way and retrieve four nearby passages. Qwen runs on this laptop through Ollama. LangChain puts the passages in a prompt, and my code checks that the model’s quote appears in the selected passage.”

## 1:40–2:35 · Show it

1. Click **Hangman**. Show six guesses, then click **See highlighted passage**. Explain that the server checked the quote against page 4. Close the viewer.
2. Select **Ask a follow-up** and ask “How many warnings do I get?” The earlier question and PDF give the app context. Show the three warnings.
3. Select **New chat**, type “When was PS5 due?” and click **Compare retrieval**. Show that the short setting found the due date, then close the comparison and press **Ask**. The date refers to Fall 2016.
4. If asked about missing information, use **Outside the course**. The handouts contain no student lounge Wi-Fi password. Use **Export notes** to keep the questions and citations.

Before presenting, open Compare retrieval once so all three indexes are ready. A fresh launch builds the two additional indexes on demand.

## 2:35–2:55 · What went wrong

“With bigger chunks, the retriever missed the due date for problem set five. Shorter passages brought it back into the top four. My main takeaway is to test retrieval and final answers separately. A quote lets the student verify an answer, but a quote alone cannot guarantee a correct summary.”

## Quick answers

- **Where is LangChain?** Open [engine.py](../src/engine.py). Point to PyPDFLoader, RecursiveCharacterTextSplitter, HuggingFaceEmbeddings, FAISS, the retriever and the prompt piped to ChatOllama and a JSON parser.
- **Where is the database?** FAISS indexes vectors in RAM. The wrapper keeps the associated text and page metadata. The index rebuilds on startup.
- **Why two models?** BGE compares meaning. Qwen writes the answer. Both work locally after setup.
- **Why no overlap?** The tested short setting retrieved all seven reference phrases. A question asking for a long explanation might benefit from overlap.
- **Why is the response instant?** Cached means this question already ran in the current session. Change the wording to show a new model call.
- **Did you fine-tune the model?** No. I supplied retrieved evidence when asking each question. The model weights stayed unchanged.
- **How did you use AI?** Codex helped write the application, run tests and prepare documentation. Explain the parts you personally reviewed and demonstrated.
