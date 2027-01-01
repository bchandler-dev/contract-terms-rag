# Which terms apply?

The terms you agree to are rarely one document. This prototype answers plain questions about AT&T's public
home internet terms by following the documents that the Consumer Service Agreement names, and shows where each
answer came from.

A personal project. Not affiliated with AT&T. Not legal advice. Check the source before relying on an answer.

<!-- Add the demo video link here -->

## What it does
- Picks the agreement version (current or prior) that applies on a given date.
- Searches that agreement, then every collected document it names, and every document those name.
- Combines meaning-based search with keyword search, using the model to suggest contract wording.
- Shows the reference chain and a link for each source.
- Is instructed to keep conflicting rules separate and to say when the documents do not answer.

## Example
*How long do I have to bring a claim?*
Two years under the Consumer Service Agreement, but one year under the Access ID, att.net and Web Services terms.

## Test results
13 questions, 31 December 2026. Answers were graded pass, partial or fail with AI assistance.

| Run | Questions | Passed | Expected sections retrieved |
|---|---|---|---|
| 1 (first version) | 10 | 6 | 15 of 17 |
| 3 | 13 | 9 | 19 of 23 |
| 4 | 13 | 11 (1 partial, 1 fail) | 21 of 23 |

Run 2, an intermediate version, is left out. Between runs I added keyword search, adjusted the prompt, added the
AT&T Guarantee page and updated some expected answers.

**Read these with care.** The tool was tuned against these same questions, so it will likely do worse on new
ones. Answers also vary from run to run.

**The miss in run 4:** asked whether AT&T could offer $40 a month and raise it a month later, the tool did not
retrieve the clause allowing rate changes at any time, although it found that clause for a differently worded
question.

## How it works

| Script | Step |
|---|---|
| `split.py` | Cuts the PDFs into sections and records which document names which |
| `build_index.py` | Embeds the sections into a local Chroma database |
| `retrieve.py`, `keyword_search.py` | Picks the version and finds the relevant sections |
| `answer.py` | Writes a cited answer |
| `app.py` | Streamlit screen; logs questions to `chat_log.md` |
| `evaluate.py` | Runs the test questions in `questions.json` |

The reference list is in [reference_map.md](reference_map.md). Models: OpenAI `text-embedding-3-small` and
`gpt-5.6-luna` by default.

## Run it (Windows PowerShell)
AT&T's documents are not included. Open the links in `sources.csv`, save each page as a PDF into `documents\`,
and name it `<doc_id>.pdf`. Then:

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env        # then add your OpenAI key to .env
    python split.py
    python build_index.py
    python evaluate.py
    streamlit run app.py

## Limits
- Home internet only: agreement sections 1 and 6. Internet Air also depends on wireless terms, which are left out.
- A "reference" is detected by name or web address. A mention is not always legal incorporation.
- Some named documents were not collected (temporary terms, speed tier and broadband pages, business guides).
- Documents are a snapshot from late December 2026.
- Version dates come from AT&T's FAQ and are written into `retrieve.py`.
- State law and your own order documents are not covered.

Built with help from Claude extending and enhancing a previous Udacity project.
