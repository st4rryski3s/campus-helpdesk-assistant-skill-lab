"""
retrieval/retrieval_engine.py
------------------------------
Lightweight, explainable retrieval engine for the Campus Helpdesk Knowledge
Assistant.

Design goals (per project spec):
    - Must be a genuine retrieval step, not a lookup table of fixed Q&A pairs.
    - Must be explainable in a college viva (no black-box embeddings).
    - Uses TF-IDF + cosine similarity (scikit-learn) over title+keywords+content,
      with keyword/title matches boosted, since those are stronger relevance
      signals than a word buried in a long article body.

Public functions (as required by the spec):
    preprocess_text()
    calculate_relevance()
    search_articles()
    retrieve_relevant_articles()
"""

from __future__ import annotations

import re
from typing import List, Dict, Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Below this cosine-similarity score, a query is treated as "unsupported"
# and the assistant escalates instead of answering. This is intentionally
# configurable/visible so it can be explained and tuned during evaluation.
RELEVANCE_THRESHOLD = 0.12

# How many top articles to surface as sources for a single question.
TOP_K = 3

# Small, standard English stop-word list (kept local so no extra NLTK
# download is required — keeps installation lightweight as per spec).
STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "i", "me", "my", "we", "our", "you", "your", "he", "she", "it", "they",
    "them", "this", "that", "these", "those", "and", "or", "but", "if",
    "then", "so", "to", "of", "in", "on", "at", "for", "with", "about",
    "as", "by", "from", "up", "down", "out", "not", "no", "do", "does",
    "did", "can", "could", "will", "would", "should", "what", "how",
    "when", "where", "why", "which", "who", "am",
}


# ---------------------------------------------------------------------------
# Step 1-2: preprocessing
# ---------------------------------------------------------------------------

def preprocess_text(text: str) -> str:
    """
    Normalizes raw text for retrieval:
        - lowercasing
        - stripping punctuation / non-alphanumeric characters
        - tokenizing on whitespace
        - removing stop words
    Returns a cleaned, space-joined string (ready for the TF-IDF vectorizer).
    """
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = text.split()
    tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]
    return " ".join(tokens)


# ---------------------------------------------------------------------------
# Step 3-7: relevance scoring
# ---------------------------------------------------------------------------

def calculate_relevance(query: str, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Computes a relevance score in [0, 1] for each article against the query,
    using TF-IDF cosine similarity over a weighted document representation
    (title and keywords are repeated to boost their influence versus the
    longer content field).

    Returns the same article dicts, each augmented with a "relevance_score"
    key, sorted by descending score.
    """
    if not articles:
        return []

    clean_query = preprocess_text(query)
    if not clean_query:
        return [{**a, "relevance_score": 0.0} for a in articles]

    documents = []
    for art in articles:
        title_clean = preprocess_text(art.get("title", ""))
        keywords_clean = preprocess_text(art.get("keywords", ""))
        content_clean = preprocess_text(art.get("content", ""))
        # Weight: title x3, keywords x3, content x1 — boosts precise matches.
        weighted_doc = " ".join([title_clean] * 3 + [keywords_clean] * 3 + [content_clean])
        documents.append(weighted_doc)

    corpus = documents + [clean_query]

    try:
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        # Happens if the corpus is entirely empty after stop-word removal.
        return [{**a, "relevance_score": 0.0} for a in articles]

    query_vector = tfidf_matrix[-1]
    doc_vectors = tfidf_matrix[:-1]
    similarities = cosine_similarity(query_vector, doc_vectors).flatten()

    scored = []
    for art, score in zip(articles, similarities):
        scored.append({**art, "relevance_score": round(float(score), 4)})

    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored


# ---------------------------------------------------------------------------
# Step 4-8: search / retrieve
# ---------------------------------------------------------------------------

def search_articles(query: str, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Runs relevance scoring across the full article set and returns every
    article with a non-zero score, ranked highest first. This is the
    general-purpose ranked-search function; retrieve_relevant_articles()
    layers the top-K + threshold policy on top of this for the Assistant.
    """
    scored = calculate_relevance(query, articles)
    return [a for a in scored if a["relevance_score"] > 0]


def retrieve_relevant_articles(
    query: str,
    articles: List[Dict[str, Any]],
    top_k: int = TOP_K,
    threshold: float = RELEVANCE_THRESHOLD,
) -> Dict[str, Any]:
    """
    Full retrieval pipeline used by the Assistant (Feature 3/4):
        1. Validate + preprocess query (handled by caller for emptiness).
        2. Score all articles.
        3. Select the top_k.
        4. Compare best score against threshold.
        5. Return a structured result describing whether the query is
           "supported" and which articles (if any) should be passed to
           the response generator.

    Returns:
        {
            "supported": bool,
            "best_score": float,
            "threshold": float,
            "articles": [ ...top-k article dicts with relevance_score... ]
        }
    """
    scored = calculate_relevance(query, articles)
    top = scored[:top_k]
    best_score = top[0]["relevance_score"] if top else 0.0

    supported = best_score >= threshold
    return {
        "supported": supported,
        "best_score": best_score,
        "threshold": threshold,
        "articles": top if supported else [],
    }
