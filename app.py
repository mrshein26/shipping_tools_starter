# main.py

import streamlit as st
from PIL import Image
from core.theme import inject_theme
from core.styles import get_custom_css  # 👈 CSS module အသစ်ကို လှမ်းခေါ်ခြင်း
from views.login_view import login_screen
from views.pdf_stamper_view import render_pdf_stamper_ui
from views.pdf_compressor_view import render_pdf_compressor_ui
from views.document_combiner_view import render_document_combiner_ui
from views.extract_forms_view import render_extract_forms_ui
from views.history_view import render_history_ui
from core.utils import add_log
from views.booking_forms_view import render_booking_forms_ui
from views.document_checker_view import render_document_checker_ui

# ၁။ Page Config
logo_img = Image.open("assets/images/TH Logo.png")
st.set_page_config(page_title="Shipping Tools - V2", page_icon=logo_img, layout="wide")

# ၂။ Login Session State
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "current_user" not in st.session_state:
    st.session_state.current_user = None

# Theme ကို App ဖွင့်ဖွင့်ချင်း Light အဖြစ် ပုံသေသတ်မှတ်ခြင်း
if "theme" not in st.session_state:
    st.session_state.theme = "Light"

# ၃။ 🔐 Login စစ်ဆေးခြင်း
if not st.session_state.logged_in:
    login_screen()
    st.stop()

# ၄။ Theme စနစ်
inject_theme()

is_dark_mode = st.session_state.get("theme", "Light") == "Dark"
custom_css = get_custom_css(is_dark_mode)
st.markdown(custom_css, unsafe_allow_html=True)

# Font + Spacing polish (Inter + Noto Sans Myanmar + anchor icon hide)
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Myanmar:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', 'Noto Sans Myanmar', -apple-system, BlinkMacSystemFont, sans-serif;
        font-variant-numeric: tabular-nums;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }

    .app-header-title {
        color: #1E40AF;
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.2;
        letter-spacing: -0.02em;
        margin: 0 0 0.35rem 0;
        padding: 0;
    }

    .app-header-sub {
        color: #64748B;
        font-size: 0.875rem;
        line-height: 1.4;
        margin: 0;
    }

    .select-tool-label {
        font-size: 1.05rem;
        font-weight: 600;
        line-height: 1.4;
        margin: 0.25rem 0 0.65rem 0;
    }

    .stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a, .stMarkdown h4 a {
        display: none !important;
    }

    hr {
        margin-top: 0.9rem !important;
        margin-bottom: 1.0rem !important;
    }

    [data-testid="stPills"] > div,
    div[role="radiogroup"] {
        gap: 0.5rem !important;
        flex-wrap: wrap !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ၅။ Header Layout
top_col1, top_col2 = st.columns([7, 3], vertical_alignment="center")
with top_col1:
    st.markdown(
        f"""
        <h1 class="app-header-title">Shipping Tools - V2</h1>
        <p class="app-header-sub">Active User: {st.session_state.current_user} | 🔐 Secure Access</p>
        """,
        unsafe_allow_html=True,
    )

with top_col2:
    theme_col, logout_col = st.columns(2)
    with theme_col:
        current_theme = st.selectbox(
            "Theme",
            ["Light", "Dark"],
            index=0 if st.session_state.theme == "Light" else 1,
            label_visibility="collapsed",
        )
        if current_theme != st.session_state.theme:
            st.session_state.theme = current_theme
            st.rerun()
    with logout_col:
        if st.button("⏻ Log Out", use_container_width=True):
            add_log(st.session_state.current_user, "Logged Out")
            st.session_state.logged_in = False
            st.rerun()

st.markdown("---")

# ၆။ 🛡️ Menu Bar စနစ်
available_tools = [
    "PDF Stamper",
    "PDF Compressor",
    "Extract Forms",
    "Document Combiner",
    "Document Checker",
    "Booking Forms",
]

if st.session_state.current_user == "admin":
    available_tools.append("Admin Tools")

st.markdown('<div class="select-tool-label">🧰 Select Tool</div>', unsafe_allow_html=True)
tool = st.pills("Select Tool Menu", available_tools, label_visibility="collapsed")

if not tool:
    tool = available_tools[0]

st.markdown("---")

# ၇။ 🔄 Tool Routers
if tool == "PDF Stamper":
    render_pdf_stamper_ui()
elif tool == "PDF Compressor":
    render_pdf_compressor_ui()
elif tool == "Extract Forms":
    render_extract_forms_ui()
elif tool == "Document Combiner":
    render_document_combiner_ui()
elif tool == "Document Checker":
    render_document_checker_ui()
elif tool == "Booking Forms":
    render_booking_forms_ui()
elif tool == "Admin Tools":
    render_history_ui()
