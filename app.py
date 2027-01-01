"""Step 5. The chat screen.   Run:  streamlit run app.py"""
import csv
from datetime import date, datetime

import streamlit as st

from answer import answer

st.set_page_config(page_title="Which terms apply?", layout="wide")
st.title("Which terms apply?")
st.caption("A personal project using public AT&T consumer documents saved 29 December 2026. "
           "Not affiliated with AT&T. Not legal advice. Check the source before relying on an answer.")

with open("sources.csv", encoding="utf-8-sig") as f:
    URLS = {row["title"]: row["url"] for row in csv.DictReader(f)}

with st.sidebar:
    as_of = st.date_input("Question is about this date", date.today())
    changed = st.date_input("Last got or changed an AT&T service (optional)", value=None)
    compare = st.checkbox("Compare with the other agreement version")

question = st.text_input("Ask about disputes, notice, fees, changes or cancellation")
if question:
    with st.spinner("Following the references..."):
        text, pieces, missing = answer(question, as_of=as_of, changed_service_on=changed,
                                       compare_versions=compare)
    with open("chat_log.md", "a", encoding="utf-8") as log:
        log.write(f"## {datetime.now():%Y-%m-%d %H:%M:%S}\n\n**Question:** {question}\n\n"
                  f"Settings: as of {as_of}; service changed {changed or 'not given'}; "
                  f"compare versions {'yes' if compare else 'no'}\n\n{text}\n\n**Sources searched**\n\n")
        for i, p in enumerate(pieces, 1):
            log.write(f"- [{i}] {p['title']}, {p['section'] or p['heading']} (PDF page {p['page']})\n")
        log.write("\n---\n\n")

    st.markdown(text.replace("$", r"\$"))
    if missing:
        st.info("Named by these terms but not collected: " + ", ".join(m.replace("_", " ") for m in missing))
    st.subheader("Sources searched")
    for i, p in enumerate(pieces, 1):
        with st.expander(f"[{i}] {p['title']}, {p['section'] or p['heading']} (PDF page {p['page']})"):
            st.write(p["chain"])
            st.text(p["text"][:600] + " ...")
            st.markdown(f"[Open the original]({URLS.get(p['title'], '')})")
