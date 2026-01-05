import streamlit as st
import fitz
from PIL import Image
import io
import warnings

warnings.filterwarnings("ignore")

from ai_brain import get_groq_response, edit_pdf_page

# -------------------------------
# PAGE CONFIG
# -------------------------------
st.set_page_config(layout="wide", page_title="AI-PDF Editor")

# -------------------------------
# SESSION STATE
# -------------------------------
if "pdf_doc" not in st.session_state:
    st.session_state.pdf_doc = None
if "pdf_name" not in st.session_state:
    st.session_state.pdf_name = ""
if "selected_page" not in st.session_state:
    st.session_state.selected_page = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "output_path" not in st.session_state:
    st.session_state.output_path = None
if "version" not in st.session_state:
    st.session_state.version = 0

# -------------------------------
# SIDEBAR
# -------------------------------
with st.sidebar:
    st.title("📂 History")

    if st.session_state.pdf_name:
        st.markdown(f"**Current:** {st.session_state.pdf_name}")

    if st.session_state.output_path:
        with open(st.session_state.output_path, "rb") as f:
            st.download_button(
                "⬇️ Download Edited PDF",
                f,
                file_name="edited_document.pdf",
                mime="application/pdf",
                use_container_width=True
            )

    if st.button("➕ New Upload"):
        st.session_state.pdf_doc = None
        st.session_state.messages = []
        st.session_state.selected_page = None
        st.session_state.output_path = None
        st.session_state.version = 0
        st.rerun()

# -------------------------------
# UPLOAD PAGE
# -------------------------------
if st.session_state.pdf_doc is None:
    st.title("AI-PDF Editor")
    uploaded = st.file_uploader("Upload PDF", type="pdf")

    if uploaded:
        with open("input.pdf", "wb") as f:
            f.write(uploaded.getbuffer())

        st.session_state.pdf_doc = fitz.open("input.pdf")
        st.session_state.pdf_name = uploaded.name
        st.rerun()

# -------------------------------
# MAIN WORKSPACE
# -------------------------------
else:
    chat_col, pdf_col = st.columns([6, 4])

    # -------- CHAT AREA --------
    with chat_col:
        st.subheader("💬 Chat with AI")

        chat_container = st.container(height=520)
        with chat_container:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        prompt = st.chat_input("e.g. On page 5, replace hardware requirements")

        if prompt:
            if st.session_state.selected_page is None:
                st.warning("❗ Please select a page first.")
            else:
                st.session_state.messages.append(
                    {"role": "user", "content": prompt}
                )

                with st.chat_message("assistant"):
                    st.markdown("🧠 Analyzing selected page...")

                    page_num = st.session_state.selected_page
                    page_text = st.session_state.pdf_doc[page_num].get_text()

                    analysis = get_groq_response(page_text, prompt)

                    if not analysis:
                        st.error("AI failed to understand request.")
                    else:
                        ok, msg = edit_pdf_page(
                            st.session_state.pdf_doc,
                            page_num,
                            analysis["target_snippet"],
                            analysis["replacement_text"]
                        )

                        if ok:
                            st.session_state.version += 1
                            output_path = f"output_v{st.session_state.version}.pdf"

                            st.session_state.pdf_doc.save(output_path)
                            st.session_state.pdf_doc.close()

                            st.session_state.pdf_doc = fitz.open(output_path)
                            st.session_state.output_path = output_path

                            st.success(msg)
                        else:
                            st.error(msg)

                st.session_state.messages.append(
                    {"role": "assistant", "content": "Done."}
                )
                st.rerun()

    # -------- PDF GRID --------
    with pdf_col:
        st.subheader("📄 Pages")

        doc = st.session_state.pdf_doc
        cols = 3

        for i in range(0, len(doc), cols):
            row = st.columns(cols)
            for j in range(cols):
                if i + j < len(doc):
                    p = i + j
                    pix = doc[p].get_pixmap(dpi=100)
                    img = Image.open(io.BytesIO(pix.tobytes()))

                    with row[j]:
                        if st.button(f"Select Page {p + 1}", key=f"p{p}"):
                            st.session_state.selected_page = p
                        st.image(img, width=250)
