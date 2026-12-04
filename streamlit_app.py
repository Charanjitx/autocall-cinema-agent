import os
import streamlit as st
from pydantic import ValidationError
from app.gemini_service import GeminiService, GeminiConfigurationError, GeminiServiceError
from app.models import ParseRequest

st.set_page_config(page_title="Autocall | Cinema Agent", page_icon="🎬", layout="wide")
st.title("🎬 Autocall")
st.caption("AI screenplay breakdown and production call sheet generator")
try:
    api_key = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
except FileNotFoundError:
    api_key = os.getenv("GEMINI_API_KEY", "")
uploaded = st.file_uploader("Upload screenplay", type=["txt", "fountain"])
default = ""
if uploaded:
    try:
        default = uploaded.getvalue().decode("utf-8-sig")
    except UnicodeDecodeError:
        st.error("Please upload a UTF-8 text file.")
screenplay = st.text_area("Screenplay", value=default, height=300, max_chars=100000)
if st.button("Generate call sheet", type="primary"):
    st.session_state.pop("call_sheet", None)
    try:
        request = ParseRequest(screenplay=screenplay)
        with st.spinner("Analyzing screenplay..."):
            st.session_state["call_sheet"] = GeminiService(api_key=api_key).parse_screenplay(request.screenplay)
    except ValidationError:
        st.error("Enter a non-empty screenplay of at most 100,000 characters.")
    except (GeminiConfigurationError, GeminiServiceError) as exc:
        st.error(str(exc))
if "call_sheet" in st.session_state:
    sheet = st.session_state["call_sheet"]
    a, b, c = st.columns(3)
    a.metric("Scenes", sheet.summary.scene_count)
    b.metric("Cast", sheet.summary.cast_count)
    c.metric("Props", sheet.summary.prop_count)
    st.caption("AI-generated call times are estimates. Confirm with the production team.")
    for scene in sheet.scenes:
        with st.expander(f"Scene {scene.scene_number} — {scene.heading}", expanded=True):
            st.write(f"{scene.location} | {scene.time_of_day}")
            st.write(scene.summary)
            st.subheader("Cast calls")
            if scene.cast:
                st.dataframe([x.model_dump() for x in scene.cast], hide_index=True)
            else:
                st.write("No cast listed.")
            st.subheader("Props")
            if scene.props:
                st.dataframe([x.model_dump() for x in scene.props], hide_index=True)
            else:
                st.write("No props listed.")
    st.download_button("Download call sheet (JSON)", sheet.model_dump_json(indent=2), "call_sheet.json", "application/json")
