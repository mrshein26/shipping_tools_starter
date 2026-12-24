# core/styles.py

def get_custom_css(is_dark_mode):
    if is_dark_mode:
        # 🌙 Dark Mode Tokens
        btn_prim_bg = "#F8FAFC"
        btn_prim_hover = "#E2E8F0"
        btn_prim_text = "#0F172A"

        btn_sec_bg = "#0F172A"
        btn_sec_border = "#334155"
        btn_sec_text = "#CBD5E1"
        btn_sec_hover = "#1E293B"

        input_bg = "#1E293B"
        input_border = "#334155"
        input_text = "#F8FAFC"
        input_placeholder = "#94A3B8"
        input_focus = "#60A5FA"

        box_unselected_bg = "#1E293B"
        box_unselected_border = "#334155"
        box_unselected_text = "#E2E8F0"
        box_hover_bg = "#334155"
        box_selected_bg = "#3B82F6"
        box_selected_text = "#FFFFFF"
    else:
        # ☀️ Light Mode Tokens
        btn_prim_bg = "#334155"
        btn_prim_hover = "#475569"
        btn_prim_text = "#FFFFFF"

        btn_sec_bg = "#FFFFFF"
        btn_sec_border = "#E2E8F0"
        btn_sec_text = "#475569"
        btn_sec_hover = "#F8FAFC"

        input_bg = "#F8FAFC"
        input_border = "#E2E8F0"
        input_text = "#0F172A"
        input_placeholder = "#94A3B8"
        input_focus = "#0F172A"

        box_unselected_bg = "#FFFFFF"
        box_unselected_border = "#E2E8F0"
        box_unselected_text = "#334155"
        box_hover_bg = "#F1F5F9"
        box_selected_bg = "#334155"
        box_selected_text = "#FFFFFF"

    return f"""
<style>
/* 🔠 Google Fonts: Inter + Noto Sans Myanmar */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Myanmar:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', 'Noto Sans Myanmar', -apple-system, BlinkMacSystemFont, sans-serif !important;
    font-variant-numeric: tabular-nums;
}}

/* Heading anchor link icon ကို ဖျောက်ရန် */
.stMarkdown h1 a, .stMarkdown h2 a, .stMarkdown h3 a, .stMarkdown h4 a {{
    display: none !important;
}}

/* Radio widget label ဖျောက်ရန် */
div[data-testid="stRadio"] [data-testid="stWidgetLabel"] {{
    display: none !important;
}}

.block-container {{
    padding-top: 1.5rem !important;
    padding-bottom: 2.25rem !important;
}}

hr {{
    margin-top: 0.85rem !important;
    margin-bottom: 1rem !important;
}}

h1, h2, h3, h4 {{
    padding-bottom: 0.25rem !important;
    margin-bottom: 0.35rem !important;
    font-weight: 600 !important;
    line-height: 1.3 !important;
}}

div[data-testid="stMarkdownContainer"] > p {{
    margin-top: 0 !important;
    margin-bottom: 0 !important;
    padding-top: 2px !important;
    padding-bottom: 4px !important;
    line-height: 1.55 !important;
}}

/* Card / Container Border Radius Consistency */
[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 12px !important;
}}

/* ========================================================
   🔲 Input Boxes (Light & Dark aware)
   ======================================================== */
div[data-baseweb="input"] > div {{
    background-color: {input_bg} !important;
    border: 1px solid {input_border} !important;
    border-radius: 8px !important;
    transition: all 0.2s ease-in-out !important;
}}
div[data-baseweb="input"] > div:focus-within {{
    border-color: {input_focus} !important;
    box-shadow: 0 0 0 1px {input_focus} !important;
}}
div[data-baseweb="input"] input {{
    color: {input_text} !important;
    font-weight: 500 !important;
}}
div[data-baseweb="input"] input::placeholder {{
    color: {input_placeholder} !important;
}}

/* ========================================================
   🔘 Buttons
   ======================================================== */
div.stButton > button {{
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0.5rem 1rem !important;
    min-height: 42px !important;
    border-radius: 8px !important;
    transition: all 0.2s ease-in-out !important;
    font-family: 'Inter', 'Noto Sans Myanmar', sans-serif !important;
}}

div.stButton > button[kind="primary"] {{
    background-color: {btn_prim_bg} !important;
    border: 1px solid {btn_prim_bg} !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06) !important;
}}
div.stButton > button[kind="primary"] p {{
    color: {btn_prim_text} !important;
    font-weight: 600 !important;
    margin: 0 !important;
}}
div.stButton > button[kind="primary"]:hover {{
    background-color: {btn_prim_hover} !important;
    border-color: {btn_prim_hover} !important;
}}

div.stButton > button[kind="secondary"] {{
    background-color: {btn_sec_bg} !important;
    border: 1px solid {btn_sec_border} !important;
}}
div.stButton > button[kind="secondary"] p {{
    color: {btn_sec_text} !important;
    font-weight: 500 !important;
    margin: 0 !important;
}}
div.stButton > button[kind="secondary"]:hover {{
    background-color: {btn_sec_hover} !important;
}}

/* ========================================================
   🔘 Radio Buttons (Clean spacing, no negative overlap)
   ======================================================== */
div[data-testid="stRadio"] {{
    margin-bottom: 0.5rem !important;
}}
div[data-testid="stRadio"] label {{
    background-color: transparent !important;
    border: none !important;
    padding: 6px 14px 6px 0 !important;
    cursor: pointer !important;
    transition: all 0.2s ease-in-out !important;
    display: flex !important;
    align-items: center !important;
}}
div[data-testid="stRadio"] label p {{
    margin: 0 !important;
    line-height: 1.4 !important;
    color: {box_unselected_text} !important;
}}
div[data-testid="stRadio"] label:hover {{
    opacity: 0.8 !important;
}}
div[data-testid="stRadio"] label[data-checked="true"] p {{
    color: {box_selected_bg} !important;
    font-weight: 600 !important;
}}

/* ========================================================
   💊 Pills Menu (st.pills) — Single Theme-Aware Rule
   ======================================================== */
.select-tool-label {{
    font-size: 1.05rem;
    font-weight: 600;
    line-height: 1.4;
    margin: 0.25rem 0 0.75rem 0 !important;
}}

div[data-testid="stPills"] {{
    margin-top: 0.35rem !important;
    margin-bottom: 0.5rem !important;
}}

div[data-testid="stPills"] > div {{
    gap: 0.55rem !important;
    row-gap: 0.6rem !important;
    flex-wrap: wrap !important;
}}

div[data-testid="stPills"] button,
button[data-testid="stPill"] {{
    background-color: {box_unselected_bg} !important;
    border: 1px solid {box_unselected_border} !important;
    border-radius: 20px !important;
    padding: 0.42rem 1rem !important;
    min-height: 38px !important;
    margin-right: 0 !important;
    transition: all 0.2s ease-in-out !important;
}}
div[data-testid="stPills"] button p,
div[data-testid="stPills"] button span,
button[data-testid="stPill"] p,
button[data-testid="stPill"] span {{
    color: {box_unselected_text} !important;
    font-weight: 500 !important;
    font-family: 'Inter', 'Noto Sans Myanmar', sans-serif !important;
}}
div[data-testid="stPills"] button:hover,
button[data-testid="stPill"]:hover {{
    background-color: {box_hover_bg} !important;
}}
div[data-testid="stPills"] button[aria-pressed="true"],
div[data-testid="stPills"] button[data-checked="true"],
button[data-testid="stPill"][aria-pressed="true"],
button[data-testid="stPill"][data-checked="true"] {{
    background-color: {box_selected_bg} !important;
    border-color: {box_selected_bg} !important;
}}
div[data-testid="stPills"] button[aria-pressed="true"] p,
div[data-testid="stPills"] button[aria-pressed="true"] span,
div[data-testid="stPills"] button[data-checked="true"] p,
div[data-testid="stPills"] button[data-checked="true"] span,
button[data-testid="stPill"][aria-pressed="true"] p,
button[data-testid="stPill"][aria-pressed="true"] span {{
    color: {box_selected_text} !important;
    font-weight: 600 !important;
}}

/* File Uploader & DataFrame Alignment */
[data-testid="stFileUploader"] section {{
    border-radius: 10px !important;
}}
.stDataFrame, [data-testid="stTable"] {{
    font-variant-numeric: tabular-nums;
}}
</style>
"""
