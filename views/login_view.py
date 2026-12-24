import base64
from pathlib import Path
import streamlit as st
from core.auth import check_credentials
from core.utils import add_log


def _load_logo_base64(path: str = "assets/images/TH Logo.png") -> str:
    logo_path = Path(path)
    if not logo_path.exists():
        return ""
    return base64.b64encode(logo_path.read_bytes()).decode("utf-8")


def login_screen():
    """Login Screen မျက်နှာပြင်ပြသရုံသက်သက် View မော်ဂျူး"""
    logo_b64 = _load_logo_base64()
    logo_html = (
        f'<img src="data:image/png;base64,{logo_b64}" alt="Shipping Portal Logo" '
        f'style="width:96px; height:96px; object-fit:contain; display:block; margin:0 auto 10px auto;" />'
        if logo_b64
        else ""
    )

    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Myanmar:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700&display=swap');

        html, body, [data-testid="stAppViewContainer"] {
            overflow: hidden !important;
            height: 100vh !important;
            background-color: #f0f2f6 !important;
            font-family: 'Plus Jakarta Sans', 'Inter', 'Noto Sans Myanmar', sans-serif !important;
            font-variant-numeric: tabular-nums;
        }
        [data-testid="stMainBlockContainer"] {
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            height: 100vh !important;
            padding: 0 !important;
        }
        [data-testid="stVerticalBlock"] {
            gap: 0px !important;
            width: 100% !important;
        }
        [data-testid="column"]:nth-of-type(2), [data-testid="stColumn"]:nth-of-type(2) {
            background-color: #ffffff !important;
            padding: 2.25rem 2rem !important;
            border-radius: 16px !important;
            box-shadow: 0px 8px 20px rgba(0, 0, 0, 0.08) !important;
            border: 1px solid #e2e8f0 !important;
            max-width: 420px !important;
            margin: 0 auto !important;
        }

        .login-title {
            text-align: center;
            color: #1E40AF;
            font-size: 1.75rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0 0 4px 0;
            line-height: 1.2;
        }
        .login-subtitle {
            text-align: center;
            color: #475569;
            margin-bottom: 22px;
            font-size: 16px;
            line-height: 1.4;
        }

        /* Form အတွင်း input များကြား သင့်တင့်သော ခြားနားချက် */
        [data-testid="stForm"] [data-testid="stTextInput"] {
            margin-bottom: 12px !important;
        }

        /* "Press Enter to submit form" hint ကို ဖျောက်ရန် */
        [data-testid="InputInstructions"] {
            display: none !important;
        }

        /* Password အကွက်နှင့် Sign In ခလုတ်ကြား ကပ်နေတာကို ခွာရန် */
        [data-testid="stFormSubmitButton"] {
            margin-top: 25px !important;
        }

        /* Sign In ခလုတ် */
        [data-testid="stFormSubmitButton"] button {
            background-color: #1E40AF !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.6rem !important;
            width: 100% !important;
        }
        [data-testid="stFormSubmitButton"] button p {
            color: #ffffff !important;
            font-size: 16px !important;
            font-weight: 700 !important;
        }
        [data-testid="stFormSubmitButton"] button:hover {
            background-color: #1e3a8a !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, col_login, _ = st.columns([1, 1.5, 1])

    with col_login:
        st.markdown(
            f"""
            {logo_html}
            <div class="login-title">Shipping Portal</div>
            <div class="login-subtitle"><b>Member</b> Login</div>
            """,
            unsafe_allow_html=True,
        )

        with st.form(key="login_form", border=False):
            u_name = st.text_input("Username", placeholder="Enter username")
            u_pass = st.text_input("Password", type="password", placeholder="Enter password")

            submit_button = st.form_submit_button("Sign In", use_container_width=True)

            if submit_button:
                if check_credentials(u_name, u_pass):
                    st.session_state.logged_in = True
                    st.session_state.current_user = u_name
                    add_log(u_name, "Logged In")
                    st.rerun()
                else:
                    st.error("❌ Invalid Username or Password")
