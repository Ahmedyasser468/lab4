import html
import os

import requests
import streamlit as st


def summarize(base_url, api_key, url="", text=""):
    """Call the Kaggle server. Returns (data, error_message)."""
    if not (base_url and api_key):
        return None, "Add the ngrok URL and API key first."
    try:
        res = requests.post(
            base_url.strip().rstrip("/") + "/summarize",
            headers={"Authorization": f"Bearer {api_key}", "ngrok-skip-browser-warning": "true"},
            json={"url": url, "text": text},
            timeout=900,
        )
        if res.status_code == 401:
            return None, "Wrong API key."
        if res.status_code == 400:
            return None, res.json()["detail"]
        res.raise_for_status()
        return res.json(), None
    except requests.Timeout:
        return None, "The server took too long. Try a shorter video."
    except (requests.RequestException, ValueError):
        return None, "Cannot reach the server. Check the notebook and the ngrok URL."


def show_summary(result):
    direction = "rtl" if result.get("lang") == "ar" else "ltr"
    st.markdown(f'<div dir="{direction}">{html.escape(result["summary"])}</div>', unsafe_allow_html=True)


st.set_page_config(page_title="Summary Studio", page_icon="📊", layout="wide")
st.markdown(
    """<style>
    .banner {background: linear-gradient(120deg, #312E81, #0E7490); color: white;
             padding: 28px 32px; border-radius: 18px; margin-bottom: 20px;}
    .banner h1 {color: white; margin: 0; padding: 0;}
    </style>
    <div class="banner"><h1>Summary Studio</h1>Turn a long video into a short read.</div>""",
    unsafe_allow_html=True,
)

with st.expander("⚙️ Server connection", expanded=not os.environ.get("RAG_URL")):
    first, second = st.columns(2)
    base_url = os.environ.get("RAG_URL") or first.text_input("ngrok URL")
    api_key = os.environ.get("API_KEY") or second.text_input("API key", type="password")

left, right = st.columns([2, 3], gap="large")

with left, st.container(border=True):
    st.subheader("1. Your video")
    link_tab, text_tab = st.tabs(["🔗 Link", "📝 Transcript"])
    with link_tab:
        url = st.text_input("YouTube link")
        if url.startswith("http") and ("youtu" in url):
            st.video(url)
        by_link = st.button("Summarize link", type="primary", use_container_width=True)
    with text_tab:
        text = st.text_area("Transcript", height=220)
        by_text = st.button("Summarize text", type="primary", use_container_width=True)

with right:
    st.subheader("2. Your summary")
    if by_link or by_text:
        st.session_state.pop("result", None)
        if not (url if by_link else text).strip():
            st.warning("This field is empty.")
        else:
            with st.spinner("Working on it..."):
                result, error = summarize(
                    base_url, api_key,
                    url=url.strip() if by_link else "",
                    text=text if by_text else "",
                )
            if error:
                st.error(error)
            else:
                st.session_state.result = result

    result = st.session_state.get("result")
    if result:
        before, after = result["words"], len(result["summary"].split())
        a, b, c = st.columns(3)
        a.metric("Video words", f"{before:,}")
        b.metric("Summary words", f"{after:,}")
        c.metric("Shorter by", f"{max(0, 1 - after / before):.0%}")
        with st.container(border=True):
            show_summary(result)
        st.download_button("Download summary", result["summary"], "summary.txt")
        with st.expander("Full transcript"):
            st.write(result["transcript"])
    else:
        st.info("Your summary will appear here.")
