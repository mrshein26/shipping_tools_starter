import streamlit as st

def inject_theme():
    if "theme" not in st.session_state:
        st.session_state.theme = "Light"

    # Light ရော Dark နှစ်ခုလုံးအတွက် နေရာလွတ်လျှော့ချမည့် Common CSS
    layout_css = """
        /* Header အပေါ်ဘက် နေရာလွတ်နှင့် အပိုင်းအခြားများ လျှော့ချခြင်း */
        .block-container {
            padding-top: 1.2rem !important;
            padding-bottom: 1.5rem !important;
        }
        header[data-testid="stHeader"] {
            height: 2.2rem !important;
        }
        div[data-testid="stVerticalBlock"] {
            gap: 0.5rem !important;
        }
        hr {
            margin: 0.35rem 0 !important;
        }
    """

    if st.session_state.theme == "Dark":
        dark_css = f"""
        <style>
        {layout_css}

        /* ၁။ အခြေခံ နောက်ခံနှင့် စာသား */
        .stApp {{ background-color: #0F172A !important; }}
        h1, h2, h3, p, label, span {{ color: #F8FAFC !important; }}
        [data-testid="stHeader"] {{ background-color: transparent !important; }}

        /* ၂။ Menu (Select Tool - Segmented Control / Button Group) */
        div[data-testid="stSegmentedControl"],
        div[data-testid="stButtonGroup"] {{
            background-color: #1E293B !important;
            border: 1px solid #475569 !important;
            border-radius: 10px !important;
            padding: 4px !important;
        }}

        /* ရွေးမထားသော ခလုတ်များကို အဖြူရောင် ဖျောက်ပြီး အမှောင်ရောင် ထားခြင်း */
        div[data-testid="stSegmentedControl"] button,
        div[data-testid="stButtonGroup"] button {{
            background-color: #1E293B !important;
            background: #1E293B !important;
            color: #CBD5E1 !important;
            border: none !important;
            border-radius: 6px !important;
        }}
        div[data-testid="stSegmentedControl"] button *,
        div[data-testid="stButtonGroup"] button * {{
            color: #CBD5E1 !important;
            background: transparent !important;
        }}

        /* ရွေးထားသော (Active) ခလုတ် */
        div[data-testid="stSegmentedControl"] button[aria-checked="true"],
        div[data-testid="stSegmentedControl"] button[data-selected="true"],
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
        div[data-testid="stButtonGroup"] button[aria-checked="true"],
        div[data-testid="stButtonGroup"] button[aria-pressed="true"] {{
            background-color: #334155 !important;
            background: #334155 !important;
            border: 1px solid #64748B !important;
        }}
        div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
        div[data-testid="stSegmentedControl"] button[data-selected="true"] *,
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"] *,
        div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
        div[data-testid="stButtonGroup"] button[aria-pressed="true"] * {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}

        /* ၃။ st.info / Alert Box */
        [data-testid="stAlert"] {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
        }}
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span,
        [data-testid="stAlert"] div {{
            color: #E2E8F0 !important;
        }}

        /* ၄။ Upload Button & Dropzone */
        [data-testid="stFileUploaderDropzone"] {{
            background-color: #1E293B !important;
            border: 2px dashed #475569 !important;
        }}
        [data-testid="stFileUploaderDropzone"] button,
        [data-testid="stFileUploaderDropzone"] button:hover {{
            background-color: #334155 !important;
            color: #FFFFFF !important;
            border: 1px solid #475569 !important;
        }}

        /* ၅။ ပုံမှန် Button နှင့် Primary Button များ */
        .stButton > button,
        button[kind="primary"],
        button[kind="secondary"] {{
            background-color: #1E293B !important;
            color: #FFFFFF !important;
            border: 1px solid #475569 !important;
        }}
        .stButton > button p,
        button[kind="primary"] p,
        button[kind="secondary"] p {{
            color: #FFFFFF !important;
        }}
        .stButton > button:hover,
        button[kind="primary"]:hover,
        button[kind="secondary"]:hover {{
            background-color: #334155 !important;
            color: #FFFFFF !important;
        }}

        /* ၆။ Dropdown / Selectbox နှင့် ဖွင့်လာသော Menu List */
        div[data-baseweb="select"] > div,
        div[data-baseweb="select"] > div:hover,
        div[data-baseweb="select"] > div:focus,
        div[data-baseweb="select"] input {{
            background-color: #1E293B !important;
            color: #FFFFFF !important;
            border-color: #475569 !important;
        }}
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] svg {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        div[data-baseweb="popover"],
        ul[role="listbox"],
        li[role="option"] {{
            background-color: #1E293B !important;
            color: #FFFFFF !important;
        }}
        li[role="option"]:hover {{
            background-color: #334155 !important;
        }}
        </style>
        """
        st.markdown(dark_css, unsafe_allow_html=True)
    else:
        light_css = f"""
        <style>
        {layout_css}

        .stApp {{ background-color: #FFFFFF !important; }}
        h1, h2, h3, p, label, span {{ color: #0F172A !important; }}
        [data-testid="stHeader"] {{ background-color: transparent !important; }}
        </style>
        """
        st.markdown(light_css, unsafe_allow_html=True)
