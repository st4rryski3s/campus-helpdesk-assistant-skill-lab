# Campus Helpdesk — Smart Knowledge Assistant

A retrieval-based IT helpdesk knowledge assistant for ABC Engineering College,
built with **Python, Streamlit and SQLite**, as a college Skill Lab project.

---

## 1. What this is

Students ask IT questions (Wi-Fi, LMS, email, exam portal, password resets,
lab systems, software access). Instead of helpdesk staff repeating the same
answers, this app:

1. Stores approved help articles in a local SQLite knowledge base.
2. Retrieves the most relevant article(s) for a student's question using
   **TF-IDF + cosine similarity** (not a fixed Q&A lookup table).
3. Generates a grounded, structured answer using **only** the retrieved
   article content — never invented information.
4. Escalates to the IT helpdesk when nothing relevant is found.
5. Logs every question/answer/sources triple for audit and history.

## 2. Project structure

```
campus_helpdesk/
├── app.py                        # Streamlit entry point (all pages)
├── requirements.txt
├── database/
│   └── db_utils.py               # All SQLite access (CRUD, stats, connection)
├── retrieval/
│   └── retrieval_engine.py       # preprocess_text, calculate_relevance,
│                                  # search_articles, retrieve_relevant_articles
├── assistant/
│   └── response_generator.py     # System prompt, MOCK MODE + optional LLM MODE
├── data/
│   ├── sample_data.py            # 11 seed articles (10 topics + 1 escalation test)
│   └── helpdesk.db                # created at first run (gitignored)
└── docs/
    └── (screenshots / report go here)
```

## 3. Setup (Windows / macOS / Linux)

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt

streamlit run app.py
```

The app opens at `http://localhost:8501`. On first run, use the sidebar
button **"🌱 Load sample knowledge base"** to seed 11 sample articles (safe
to click multiple times — it only inserts when the table is empty).

## 4. LLM integration (optional)

By default the app runs in **MOCK MODE** — fully functional, no API key
needed. To enable real LLM-generated answers (still grounded strictly in
retrieved article content):

```bash
export ANTHROPIC_API_KEY=sk-...   # macOS/Linux
set ANTHROPIC_API_KEY=sk-...      # Windows cmd
```

Never commit this key to GitHub. `.env` / API keys are excluded via
`.gitignore`. If the API call fails for any reason, the app automatically
falls back to MOCK MODE so it never breaks during a presentation.

## 5. Database schema

**`articles`**: `article_id` (PK), `title`, `category`, `content`, `keywords`, `updated_at`
**`conversations`**: `conversation_id` (PK), `user_question`, `retrieved_article_ids` (JSON list), `assistant_answer`, `created_at`

## 6. Retrieval design (viva talking points)

- Text is lowercased, punctuation-stripped, stop-word filtered (`preprocess_text`).
- Each article is represented as a weighted document: title ×3 + keywords ×3 + content ×1,
  then vectorized with TF-IDF alongside the query (`calculate_relevance`).
- Cosine similarity ranks articles; top-3 are candidates.
- If the best score is below `RELEVANCE_THRESHOLD = 0.12`, the query is
  **escalated** instead of answered — this prevents the assistant from ever
  forcing an answer out of unrelated articles.
- `search_articles()` is the general ranked-search function; `retrieve_relevant_articles()`
  layers the top-k + threshold policy on top for the Assistant page.

## 7. System prompt

See `assistant/response_generator.py::SYSTEM_PROMPT`, also viewable inside the
app on the **About & System Prompt** page. It enforces: context-only answers,
no invented steps, no credential requests, explicit escalation when
information is insufficient, and clear source attribution.

## 8. Known prototype limitations

- No login/authentication on Knowledge Base Management (documented, intentional
  for this academic prototype).
- TF-IDF retrieval is explainable but simpler than a trained embedding model —
  this is a deliberate lightweight-dependency tradeoff.
- Sample article "IT Helpdesk Contact" details are placeholders, not real
  college information.

## 9. Git / GitHub practice notes

Suggested `.gitignore`:
```
venv/
__pycache__/
*.pyc
data/helpdesk.db
.env
```
Commit in logical stages: database layer → retrieval engine → response
generator → UI pages → sample data → docs, for a clean, explainable commit
history during evaluation.
