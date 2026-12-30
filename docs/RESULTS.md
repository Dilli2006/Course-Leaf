# Courseleaf evaluation

30 December 2026 · MIT OpenCourseWare 6.0001 · Four public PDFs, 42 pages

## Retrieval experiment

For seven questions we checked whether a literal reference phrase appeared in the correct document in the top four results. Ranks follow the order in [questions.json](../tests/questions.json). The embedding model, source filter and deadline prioritization were the same in all three final runs.

| Characters | Overlap | Chunks | First matching ranks | Hits |
|---:|---:|---:|---|---:|
| 180 | 0 | 434 | 1, 1, 3, 2, 1, 2, 1 | 7/7 |
| 480 | 80 | 195 | 1, 1, 1, 1, 3, 1, miss | 6/7 |
| 900 | 140 | 109 | 1, 2, 1, 1, 3, 1, miss | 6/7 |

The two longer settings missed the PS5 due date. The shortest setting found all seven reference phrases and uses more vectors. It can split longer rules across boundaries. Size and overlap changed together, so these results do not isolate the effect of overlap.

## What needed fixing

The 900-character run scored 9/10. The first 180-character run also scored 9/10. In the second run, FAISS returned the right deadline in third place but the model still declined. For questions containing “due” or “deadline”, the final code promotes any retrieved passage with a Due label. The prompt also clarifies problem set abbreviations and instructs the model to use this field. The next run cited page 1 correctly. Both changes were tested together.

The early prototype sometimes duplicated sentences or returned an invalid structure for an unknown answer. The final app requests a single claim using a JSON schema and filters duplicate statements. One cold Ollama startup exceeded 100 seconds but a later attempt succeeded. The installed LangChain Community integration issues a deprecation warning. The tested versions are locked.

## Final browser API test

**10/10 checks passed.** For each supported question the evaluator requires a source filename prefix and a matching answer pattern in a verified claim. For unknowns it expects a successful response with no claim. Two requests were declined by the missing-year check before generation. One unrelated question was declined through the model path. These are development examples used during tuning, not an independent benchmark. The checks cannot establish that every generated sentence is correct.

| Question | Generated response | Source or path |
|---|---|---|
| How many guesses do players start with in Hangman? | Players start with 6 guesses in Hangman. | PS2 - Hangman.pdf p. 4 |
| How many warnings does a Hangman player get? | A Hangman player gets 3 warnings. | PS2 - Hangman.pdf p. 8 |
| What percentage of the house price is the down payment in PS1? | The required down payment percentage is 0.25 (or 25%). | PS1 - House Hunting.pdf p. 2 |
| Which search algorithm should I use in PS1 to find the best savings rate? | Use bisection search to find the best savings rate. | PS1 - House Hunting.pdf p. 4 |
| How many points does the wildcard itself earn in the Word Game? | The player does not receive any points for using the wildcard. | PS3 - Word Game.pdf p. 6 |
| What is the trigger configuration filename in PS5? | The trigger configuration filename is triggers.txt. | PS5 - RSS Feed Filter.pdf p. 10 |
| When was PS5 due? | PS5 was due on Wednesday, October 19, 2016 at 11:59pm. | PS5 - RSS Feed Filter.pdf p. 1 |
| What is the deadline to submit PS5 in 2027? | I couldn't find that in the source documents. | Year check |
| What is the Wi-Fi password for the student lounge? | I couldn't find that in the source documents. | qwen3.5:4b |
| Who won the 2011 Cricket World Cup? | I couldn't find that in the source documents. | Year check |


## Reviewer features

The ten original questions passed again after the chat update. The separate browser walkthrough confirmed that the Hangman citation highlighted its supporting text on page 4 and the linked follow-up returned three warnings. The comparison returned 434, 195 and 109 passages across the indexes. The exported transcript included both questions and a page reference. New chat cleared the visible turns. The viewport check found no horizontal overflow at 390 pixels.

These checks cover one local user. A public multi-user service would require separate access controls, load testing and deployment work.
