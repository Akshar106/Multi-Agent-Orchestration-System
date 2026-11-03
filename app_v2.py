"""
One.IU App Finder — Streamlit client for the v2 router API
==========================================================
All routing happens in the API; this page only calls it.
Run (from the repo root), in two terminals:
    uvicorn oneiu_router.api:app --host 127.0.0.1 --port 8765
    streamlit run app_v2.py --client.showSidebarNavigation false
Set ONEIU_API_URL if the API is somewhere other than http://127.0.0.1:8765.
"""

import os

import requests
import streamlit as st

API_URL = os.getenv("ONEIU_API_URL", "http://127.0.0.1:8765").rstrip("/")
SUPPORT = "https://uits.iu.edu/get-help/index.html"

st.set_page_config(page_title="One.IU App Finder", page_icon="🧭", layout="centered")
st.title("One.IU App Finder")
st.write("Tell us what you need to do and we'll point you to the right IU application.")

if "response" not in st.session_state:
    st.session_state.response = None
    st.session_state.feedback = {}


def call(path: str, payload: dict) -> requests.Response:
    return requests.post(f"{API_URL}{path}", json=payload, timeout=15)


role  = st.selectbox("I am a…", ["student", "faculty", "staff"])
query = st.text_area("What do you need to do?", max_chars=500, height=90,
                     placeholder="e.g. I need to pay my tuition and set up Duo on my new phone")

if st.button("Find my app", type="primary") and query.strip():
    try:
        with st.spinner("Finding the right app…"):
            resp = call("/v1/route", {"query": query, "role": role})
        resp.raise_for_status()
        st.session_state.response = resp.json()
        st.session_state.feedback = {}
    except requests.RequestException as e:
        st.session_state.response = None
        st.error(f"The router service isn't reachable right now ({type(e).__name__}). "
                 f"Please try again, or contact the [UITS Support Center]({SUPPORT}).")

r = st.session_state.response
if r:
    st.divider()
    status = r["status"]

    if status == "routed":
        for i, task in enumerate(r["tasks"]):
            app = task["app"]
            st.markdown(f"**{task['text']}**")
            if not app:
                st.info("No One.IU app handles this part. The IU office responsible for it, or the "
                        f"[UITS Support Center]({SUPPORT}), can help.")
                continue
            st.link_button(f"Open {app['name']}", app["url"], type="primary")
            if task.get("reason"):
                st.caption(task["reason"])
            if task["alternatives"]:
                st.caption("Not quite? Try " + " · ".join(
                    f"[{a['name']}]({a['url']})" for a in task["alternatives"]))

            given = st.session_state.feedback.get(i)
            if given is None:
                c1, c2, _ = st.columns([1, 1, 4])
                for col, helpful, label in ((c1, True, "👍 Right app"), (c2, False, "👎 Wrong app")):
                    if col.button(label, key=f"fb-{r['request_id']}-{i}-{helpful}"):
                        try:
                            call("/v1/feedback", {"request_id": r["request_id"], "task_index": i,
                                                  "app_id": app["id"], "helpful": helpful})
                        except requests.RequestException:
                            pass
                        st.session_state.feedback[i] = helpful
                        st.rerun()
            else:
                st.caption("Thanks for the feedback!")
            st.write("")

    elif status in ("clarify", "suggest"):
        if status == "clarify":
            st.warning(f"💬 {r['clarifying_question']}")
        else:
            st.warning(r["message"])
        if r["suggestions"]:
            st.write("Closest matches:")
            for app in r["suggestions"]:
                st.link_button(f"→ {app['name']}", app["url"])

    elif status == "no_app":
        st.info(f"{r['message']}  \n[UITS Support Center]({SUPPORT})")

    else:  # out_of_scope, gibberish, invalid
        st.error(r["message"])

    with st.expander("Details"):
        meta = r["meta"]
        st.write(f"Decided by **{meta['decided_by']}** in {meta['latency_ms']:.0f} ms"
                 + (" — LLM unavailable, showing closest matches" if meta["degraded"] else ""))
        st.json({"timings_ms": meta["timings_ms"], "catalog_version": meta["catalog_version"],
                 "request_id": r["request_id"]})
