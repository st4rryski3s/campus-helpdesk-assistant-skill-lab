"""
app.py
-------
CAMPUS HELPDESK — Smart Knowledge Assistant
Main Streamlit application entry point.

Run with:
    streamlit run app.py
"""

import sys
import os
import json

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import db_utils
from retrieval import retrieval_engine
from assistant import response_generator
from data.sample_data import load_sample_articles

# ---------------------------------------------------------------------------
# Page config + one-time setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Campus Helpdesk — Smart Knowledge Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

db_utils.initialize_database()


# ---------------------------------------------------------------------------
# Global styling (premium look, dark/light aware)
# ---------------------------------------------------------------------------

st.markdown(
    """
    <style>
    :root {
        --accent: #5b8def;
        --accent-soft: rgba(91, 141, 239, 0.12);
        --card-bg: rgba(127, 127, 127, 0.06);
        --card-border: rgba(127, 127, 127, 0.18);
    }
    .block-container { padding-top: 2rem; max-width: 1200px; }
    .chd-hero {
        padding: 1.4rem 1.8rem;
        border-radius: 16px;
        background: linear-gradient(135deg, var(--accent-soft), transparent 70%);
        border: 1px solid var(--card-border);
        margin-bottom: 1.4rem;
    }
    .chd-hero h1 { margin: 0 0 0.2rem 0; font-size: 1.7rem; }
    .chd-hero p { margin: 0; opacity: 0.75; font-size: 0.95rem; }
    .chd-card {
        padding: 1rem 1.2rem;
        border-radius: 14px;
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        margin-bottom: 0.8rem;
    }
    .chd-badge {
        display: inline-block;
        padding: 0.2rem 0.7rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        background: var(--accent-soft);
        color: var(--accent);
        border: 1px solid var(--accent);
        margin-bottom: 0.5rem;
    }
    .chd-score {
        font-size: 0.78rem;
        opacity: 0.65;
        font-family: monospace;
    }
    .chd-escalation {
        padding: 1rem 1.2rem;
        border-radius: 14px;
        background: rgba(239, 91, 91, 0.08);
        border: 1px solid rgba(239, 91, 91, 0.4);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

st.sidebar.markdown("## 🎓 Campus Helpdesk")
st.sidebar.caption("Smart Knowledge Assistant — ABC Engineering College")

page = st.sidebar.radio(
    "Navigate",
    [
        "💬 Ask Helpdesk Assistant",
        "🔎 Search Knowledge Base",
        "📚 Knowledge Base Management",
        "🕘 Conversation History",
        "ℹ️ About & System Prompt",
    ],
    label_visibility="collapsed",
)

st.sidebar.divider()

mode_label = response_generator.get_mode_label()
if "AI MODE" in mode_label:
    st.sidebar.success(f"🟢 {mode_label}")
else:
    st.sidebar.warning(f"🟡 {mode_label}")

conn_status = db_utils.check_connection_status()
if conn_status["connected"]:
    st.sidebar.caption(f"Database OK · {conn_status['size_kb']} KB")
else:
    st.sidebar.error("Database connection failed.")

st.sidebar.divider()
if st.sidebar.button("🌱 Load sample knowledge base", use_container_width=True):
    result = load_sample_articles()
    if result["skipped"]:
        st.sidebar.info(f"Skipped: {result['reason']}")
    else:
        st.sidebar.success(f"Inserted {result['inserted']} sample articles.")
        st.rerun()


# ---------------------------------------------------------------------------
# PAGE: Ask Helpdesk Assistant  (Feature 3 + 4)
# ---------------------------------------------------------------------------

def page_ask_assistant():
    st.markdown(
        """
        <div class="chd-hero">
            <h1>💬 Ask Helpdesk Assistant</h1>
            <p>Ask any IT-related question. Answers are generated only from
            approved knowledge-base articles retrieved for your question.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    mode_label = response_generator.get_mode_label()
    st.markdown(f'<span class="chd-badge">{mode_label}</span>', unsafe_allow_html=True)

    example_questions = [
        "How do I connect to college Wi-Fi?",
        "I cannot access the LMS. What should I do?",
        "How can I configure my college email?",
        "How do I reset my college account password?",
        "My browser is not opening the examination portal.",
        "The laboratory computer is not responding.",
    ]

    st.write("**Try an example question:**")
    cols = st.columns(3)
    for i, eq in enumerate(example_questions):
        if cols[i % 3].button(eq, key=f"example_{i}", use_container_width=True):
            st.session_state["question_input"] = eq

    question = st.text_area(
        "Your question",
        key="question_input",
        placeholder="e.g. My LMS login keeps failing, what should I do?",
        height=90,
    )

    submit = st.button("🔍 Get Answer", type="primary", use_container_width=True)

    if submit:
        if not question or not question.strip():
            st.error("Please enter a question before submitting.")
            return

        all_articles = db_utils.get_all_articles()
        if not all_articles:
            st.warning(
                "The knowledge base is currently empty. Use the sidebar button "
                "to load sample articles, or add articles in the Knowledge Base "
                "Management page."
            )
            return

        with st.spinner("Retrieving relevant articles..."):
            retrieval_result = retrieval_engine.retrieve_relevant_articles(question, all_articles)

        if not retrieval_result["supported"]:
            response = response_generator.build_escalation_response()
            db_utils.save_conversation(question, [], response["answer"])
            st.markdown(
                f'<div class="chd-escalation">⚠️ <b>No sufficiently relevant article found</b> '
                f'(best match score: {retrieval_result["best_score"]:.3f}, '
                f'threshold: {retrieval_result["threshold"]:.3f})<br><br>'
                f'{response["answer"]}</div>',
                unsafe_allow_html=True,
            )
            return

        with st.spinner("Generating grounded response..."):
            response = response_generator.generate_response(question, retrieval_result["articles"])

        article_ids = [a["article_id"] for a in retrieval_result["articles"]]
        db_utils.save_conversation(question, article_ids, response["answer"])

        st.markdown("### 📝 Answer")
        st.markdown(f'<div class="chd-card">{response["answer"]}</div>', unsafe_allow_html=True)

        st.markdown("### 📎 Retrieved Sources")
        for src in response["sources"]:
            st.markdown(
                f'<div class="chd-card"><b>{src["title"]}</b> '
                f'<span class="chd-badge">{src["category"]}</span>'
                f'<div class="chd-score">relevance score: {src["relevance_score"]:.3f}</div></div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# PAGE: Search Knowledge Base (Feature 2)
# ---------------------------------------------------------------------------

def page_search_kb():
    st.markdown(
        """
        <div class="chd-hero">
            <h1>🔎 Search Knowledge Base</h1>
            <p>Search approved articles directly by title, keywords or content.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([3, 1])
    query = col1.text_input("Search term", placeholder="e.g. password, wifi, exam portal")
    category_filter = col2.selectbox(
        "Category", ["All Categories"] + db_utils.VALID_CATEGORIES
    )

    if query.strip():
        results = db_utils.search_articles_sql(query, category_filter)
    else:
        all_articles = db_utils.get_all_articles()
        if category_filter != "All Categories":
            results = [a for a in all_articles if a["category"] == category_filter]
        else:
            results = all_articles

    st.caption(f"**{len(results)}** matching article(s) found.")

    if not results:
        st.info("No articles match your search. Try a different term or category.")
        return

    for art in results:
        with st.expander(f"📄 {art['title']}  ·  {art['category']}"):
            st.write(art["content"])
            st.caption(f"Keywords: {art['keywords']}")
            st.caption(f"Last updated: {art['updated_at']}")


# ---------------------------------------------------------------------------
# PAGE: Knowledge Base Management (Feature 1)
# ---------------------------------------------------------------------------

def page_kb_management():
    st.markdown(
        """
        <div class="chd-hero">
            <h1>📚 Knowledge Base Management</h1>
            <p>Add, edit, and remove approved help articles. <i>Prototype note:
            this page has no login/authorization layer — in a production
            deployment it would be restricted to helpdesk staff.</i></p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_add, tab_view, tab_edit = st.tabs(["➕ Add Article", "📋 View All Articles", "✏️ Edit / Delete"])

    with tab_add:
        with st.form("add_article_form", clear_on_submit=True):
            title = st.text_input("Article Title")
            category = st.selectbox("Category", db_utils.VALID_CATEGORIES)
            keywords = st.text_input("Keywords (comma-separated)")
            content = st.text_area("Article Content", height=180)
            submitted = st.form_submit_button("Add Article", type="primary")

            if submitted:
                result = db_utils.insert_article(title, category, content, keywords)
                if result["success"]:
                    st.success(f"Article added successfully (ID: {result['article_id']}).")
                else:
                    st.error(result["error"])

    with tab_view:
        articles = db_utils.get_all_articles()
        st.caption(f"Total articles: **{len(articles)}**")
        if not articles:
            st.info("No articles yet. Add one, or load the sample knowledge base from the sidebar.")
        for art in articles:
            with st.expander(f"#{art['article_id']} · {art['title']} · {art['category']}"):
                st.write(art["content"])
                st.caption(f"Keywords: {art['keywords']}")
                st.caption(f"Last updated: {art['updated_at']}")

    with tab_edit:
        articles = db_utils.get_all_articles()
        if not articles:
            st.info("No articles available to edit.")
        else:
            options = {f"#{a['article_id']} · {a['title']}": a["article_id"] for a in articles}
            selected_label = st.selectbox("Select an article", list(options.keys()))
            selected_id = options[selected_label]
            article = db_utils.get_article_by_id(selected_id)

            with st.form("edit_article_form"):
                new_title = st.text_input("Article Title", value=article["title"])
                new_category = st.selectbox(
                    "Category",
                    db_utils.VALID_CATEGORIES,
                    index=db_utils.VALID_CATEGORIES.index(article["category"]),
                )
                new_keywords = st.text_input("Keywords", value=article["keywords"])
                new_content = st.text_area("Article Content", value=article["content"], height=180)

                col_update, col_delete = st.columns(2)
                update_clicked = col_update.form_submit_button("💾 Save Changes", type="primary")
                delete_confirm = col_delete.checkbox("Confirm deletion")
                delete_clicked = col_delete.form_submit_button("🗑️ Delete Article")

                if update_clicked:
                    result = db_utils.update_article(
                        selected_id, new_title, new_category, new_content, new_keywords
                    )
                    if result["success"]:
                        st.success("Article updated successfully.")
                        st.rerun()
                    else:
                        st.error(result["error"])

                if delete_clicked:
                    if not delete_confirm:
                        st.error("Please check 'Confirm deletion' before deleting.")
                    else:
                        result = db_utils.delete_article(selected_id)
                        if result["success"]:
                            st.success("Article deleted.")
                            st.rerun()
                        else:
                            st.error(result["error"])


# ---------------------------------------------------------------------------
# PAGE: Conversation History (Feature 5)
# ---------------------------------------------------------------------------

def page_conversation_history():
    st.markdown(
        """
        <div class="chd-hero">
            <h1>🕘 Conversation History</h1>
            <p>Every question asked to the assistant, with the answer and sources used.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    search_q = st.text_input("Search previous questions/answers", placeholder="e.g. password")
    conversations = db_utils.search_conversations(search_q) if search_q.strip() else db_utils.get_all_conversations()

    st.caption(f"**{len(conversations)}** conversation(s) found.")

    if not conversations:
        st.info("No conversations yet. Ask a question on the Assistant page to get started.")
        return

    for convo in conversations:
        label = f"🕐 {convo['created_at']} — {convo['user_question'][:70]}"
        with st.expander(label):
            st.markdown(f"**Question:** {convo['user_question']}")
            st.markdown("**Answer:**")
            st.markdown(convo["assistant_answer"])

            if convo["retrieved_article_ids"]:
                sources = db_utils.get_articles_by_ids(convo["retrieved_article_ids"])
                st.markdown("**Source articles:**")
                for s in sources:
                    st.caption(f"• {s['title']} ({s['category']})")
            else:
                st.caption("⚠️ No source articles — this was an escalated/unsupported query.")


# ---------------------------------------------------------------------------
# PAGE: About & System Prompt
# ---------------------------------------------------------------------------

def page_about():
    st.markdown(
        """
        <div class="chd-hero">
            <h1>ℹ️ About This Assistant</h1>
            <p>Documentation, statistics, and the governing system prompt.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stats = db_utils.get_kb_statistics()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Articles", stats["total_articles"])
    c2.metric("Total Conversations", stats["total_conversations"])
    c3.metric("Escalated Queries", stats["unsupported_conversations"])

    if stats["articles_by_category"]:
        st.bar_chart(stats["articles_by_category"])

    st.divider()
    st.markdown("### How retrieval works")
    st.write(
        f"Questions are matched against article title, keywords and content using "
        f"TF-IDF + cosine similarity (scikit-learn). Title and keyword matches are "
        f"weighted more heavily than body content. The top match must score at least "
        f"**{retrieval_engine.RELEVANCE_THRESHOLD}** (on a 0–1 scale) or the query is "
        f"escalated to the IT helpdesk instead of being answered."
    )

    st.markdown("### Governing system prompt")
    st.code(response_generator.SYSTEM_PROMPT, language="markdown")

    st.markdown("### Prototype limitations (for presentation transparency)")
    st.markdown(
        "- No authentication/login system — Knowledge Base Management is open to any user of this prototype.\n"
        "- LLM integration is optional; without an `ANTHROPIC_API_KEY` set in the environment, "
        "the app runs fully in MOCK MODE and remains completely functional.\n"
        "- Retrieval is TF-IDF based (explainable, lightweight) rather than a trained embedding model.\n"
        "- Contact details in sample articles are placeholders, not real college information."
    )


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

if page == "💬 Ask Helpdesk Assistant":
    page_ask_assistant()
elif page == "🔎 Search Knowledge Base":
    page_search_kb()
elif page == "📚 Knowledge Base Management":
    page_kb_management()
elif page == "🕘 Conversation History":
    page_conversation_history()
elif page == "ℹ️ About & System Prompt":
    page_about()
