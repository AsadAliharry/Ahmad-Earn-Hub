import streamlit as st
import pandas as pd
from datetime import datetime
import db
import ocr_extractor

st.set_page_config(page_title="Seller Portal | Ahmad Earn Hub", page_icon="📦", layout="wide")

# ---------- SELLER THEME (VISUAL ONLY) ----------
st.markdown(
    """
    <style>
    :root {
        --seller-ink: #16352d;
        --seller-muted: #647b72;
        --seller-green: #087f5b;
        --seller-green-dark: #066448;
        --seller-mint: #e9f7f0;
        --seller-line: #dcebe3;
    }
    .stApp {
        background: linear-gradient(135deg, #f5fbf7 0%, #eef8f2 48%, #f8fbfa 100%);
        color: var(--seller-ink);
    }
    [data-testid="stHeader"] { background: rgba(245, 251, 247, .88); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #e4f4eb 0%, #f2faf5 100%);
        border-right: 1px solid var(--seller-line);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #24483b; }
    h1, h2, h3 { color: #153f32 !important; letter-spacing: -.025em; }
    [data-testid="stTabs"] [role="tablist"] {
        gap: .45rem; border-bottom: 1px solid var(--seller-line);
    }
    [data-testid="stTabs"] button[role="tab"] {
        border-radius: 10px 10px 0 0; padding: .65rem 1rem;
        color: #557267; font-weight: 650;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #087f5b; background: #e4f5eb;
        border-bottom: 3px solid #0b956b;
    }
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px; border: 1px solid #0b805d;
        background: linear-gradient(135deg, #0b956b, #087653);
        color: white; font-weight: 650; min-height: 2.65rem;
        box-shadow: 0 3px 9px rgba(8, 127, 91, .13);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #066448; background: #066448; color: white;
    }
    [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    [data-testid="stNumberInput"] input {
        border-radius: 9px; border-color: #cfe2d7; background: #fff;
    }
    [data-testid="stAlert"] { border-radius: 12px; }
    [data-testid="stExpander"] {
        border: 1px solid var(--seller-line); border-radius: 12px;
        background: rgba(255,255,255,.82);
    }
    [data-testid="stDataFrame"] { border: 1px solid var(--seller-line); border-radius: 12px; overflow: hidden; }
    hr { border-color: var(--seller-line); }
    
    /* Full seller UI skin: all controls and surfaces */
    [data-testid="stAppViewContainer"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { padding-top: 2rem; padding-bottom: 3rem; }
    [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"],
    [data-testid="stFileUploader"], [data-testid="stExpander"],
    [data-testid="stMetric"], [data-testid="stAlert"] {
        border-radius: 14px !important;
    }
    .stButton > button, .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stPopover"] button {
        width: 100%; min-height: 2.7rem; border-radius: 10px !important;
        border: 1px solid #087653 !important;
        background: linear-gradient(135deg, #0b956b 0%, #087653 100%) !important;
        color: #fff !important; font-weight: 700 !important;
        transition: all .18s ease; box-shadow: 0 4px 12px rgba(8,127,91,.16);
    }
    .stButton > button:hover, .stDownloadButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stPopover"] button:hover {
        background: linear-gradient(135deg, #087f5b, #055b43) !important;
        border-color: #055b43 !important; transform: translateY(-1px);
    }
    .stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
        outline: 3px solid rgba(11,149,107,.28) !important; outline-offset: 2px;
    }
    .stButton > button:disabled, .stDownloadButton > button:disabled {
        background: #b8d7c8 !important; color: #f7fffa !important;
        border-color: #b8d7c8 !important; box-shadow: none;
    }
    input, textarea, [data-baseweb="select"] > div,
    [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input {
        border-radius: 10px !important; border-color: #c8dfd2 !important;
        background: #fff !important; color: #16352d !important;
    }
    input:focus, textarea:focus, [data-baseweb="select"] > div:focus-within {
        border-color: #0b956b !important; box-shadow: 0 0 0 2px rgba(11,149,107,.13) !important;
    }
    [data-testid="stFileUploader"] section {
        background: #f5fbf7; border: 1px dashed #8ebda4; border-radius: 12px;
    }
    [data-testid="stFileUploader"] button {
        background: #e3f4e9 !important; color: #087653 !important;
        border: 1px solid #b9ddc8 !important; border-radius: 8px !important;
    }
    [data-testid="stCheckbox"] label, [data-testid="stRadio"] label {
        color: #24483b !important;
    }
    [data-testid="stCheckbox"] input:checked + div,
    [data-testid="stRadio"] input:checked + div { background: #0b956b !important; border-color: #0b956b !important; }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid #dcebe3 !important; border-radius: 12px !important;
        background: #fff; overflow: hidden;
    }
    [data-testid="stCode"], pre {
        border: 1px solid #dcebe3 !important; border-radius: 10px !important;
        background: #f2f8f4 !important; color: #1a3c30 !important;
    }
    [data-testid="stAlert"] { border: 1px solid #dcebe3; }
    [data-testid="stExpander"] summary { color: #174936; font-weight: 650; }
    [data-testid="stMetric"] { background: rgba(255,255,255,.88); border: 1px solid #dcebe3; }
    [data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color: #174936 !important; }
    a { color: #087f5b !important; }
    ::selection { background: #bdebd2; color: #123b2b; }

    </style>
    """,
    unsafe_allow_html=True,
)



@st.cache_resource
def setup_db():
    db.init_db()
    return True


setup_db()

if "seller_user" not in st.session_state:
    st.session_state.seller_user = None

if not st.session_state.seller_user:
    saved_token = st.query_params.get("session")
    if saved_token:
        restored = db.get_user_by_token(saved_token, required_role="seller")
        if restored:
            st.session_state.seller_user = restored

# ---------- LOGIN / SIGNUP ----------
if not st.session_state.seller_user:
    st.title("📦 Ahmad Earn Hub — Seller Portal")
    tab1, tab2 = st.tabs(["Login", "New Seller Signup"])

    with tab1:
        email = st.text_input("Email", key="s_login_email")
        password = st.text_input("Password", type="password", key="s_login_pw")
        if st.button("Login", type="primary"):
            user = db.authenticate(email, password, required_role="seller")
            if user:
                token = db.create_session_token(user["tenant_id"])
                st.query_params["session"] = token
                st.session_state.seller_user = user
                st.rerun()
            else:
                st.error("Email ya password ghalat hai (ya ye account delete/disabled ho chuka hai).")

    with tab2:
        name = st.text_input("Full Name")
        r_email = st.text_input("Email", key="s_reg_email")
        r_wa = st.text_input("WhatsApp Number (e.g. 923001234567)")
        r_pw = st.text_input("Password", type="password", key="s_reg_pw")
        if st.button("Create Seller Account"):
            if name and r_email and r_pw:
                ok, msg = db.register_seller(name, r_email, r_pw, r_wa)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("Saari fields fill karein.")
    st.stop()

# ---------- LOGGED IN SELLER ----------
user = st.session_state.seller_user
tid = user["tenant_id"]

with st.sidebar:
    st.markdown(f"### 👤 {user['name']}")
    st.caption(f"ID: `{tid}`")
    st.caption(f"Rate: **PKR {user['custom_rate']} / account**")
    if st.button("Logout"):
        db.delete_session_token(st.query_params.get("session", ""))
        st.query_params.clear()
        st.session_state.seller_user = None
        st.rerun()

st.title("Seller Dashboard")
t_upload, t_reports, t_payout = st.tabs(["📤 Upload Accounts (OCR / Paste)", "📊 My Reports & History", "💳 Payout Profile"])

with t_upload:
    today_str = datetime.now().strftime("%Y-%m-%d")
    today_day = datetime.now().strftime("%A")
    st.info(f"Aaj ki Date & Day: **{today_str} ({today_day})** — Har submission is date ke sath save hogi.")

    ocr_file = st.file_uploader("Upload Screenshot / Photo (OCR se emails nikalein)", type=["png", "jpg", "jpeg", "webp"])
    extracted_text = ""
    if ocr_file:
        with st.spinner("OCR scan chal raha hai..."):
            extracted_text = ocr_extractor.extract_text_from_image(ocr_file)
            emails_found = ocr_extractor.parse_account_lines(extracted_text)
            if emails_found:
                extracted_text = "\n".join([f"{e}:{p}" if p else e for e, p in emails_found])
                st.success(f"{len(emails_found)} accounts screenshot se extract ho gaye!")
            else:
                st.warning("Image se koi email nahi mili. Saaf screenshot upload karein.")

    raw_input = st.text_area(
        "Paste Accounts (email:password ya sirf email, ek line par ek)",
        value=extracted_text,
        height=200
    )

    if st.button("Submit Today's Accounts", type="primary"):
        parsed = ocr_extractor.parse_account_lines(raw_input)
        if not parsed:
            st.warning("Koi valid email nahi mili.")
        else:
            added, skipped = db.add_accounts(tid, parsed, today_str)
            st.success(f"Done! {added} accounts submit ho gaye ({skipped} duplicates skip hue).")

with t_reports:
    reps = db.get_reports(tenant_id=tid)
    if reps:
        for r in reps:
            badge = "✅ All Good" if r["status"] == "all_good" else "⚠️ Defects Returned"
            with st.expander(f"{r['report_date']} ({r['report_day']}) — {badge} | Payout: PKR {r['payout_amount']}"):
                st.write(r["message"])
                if r["bad_emails_json"]:
                    st.markdown("**Returned / Bad Emails (with Reason):**")
                    st.code(r["bad_emails_json"], language=None)
                    st.download_button(
                        "📄 Download Returned List (TXT)",
                        data=r["bad_emails_json"],
                        file_name=f"returned_{r['report_date']}.txt",
                        mime="text/plain",
                        key=f"dl_bad_{r['id']}"
                    )
                if st.button("Clear Today's View (Save to Admin History)", key=f"arch_{r['id']}"):
                    db.archive_seller_day(tid, r["report_date"])
                    st.success("Report clear ho gayi aur Admin History mein safe ho gayi!")
                    st.rerun()
    else:
        st.info("Abhi koi report nahi aayi.")

    st.subheader("Active Uploaded Accounts")
    my_accs = db.get_accounts(tenant_id=tid, include_archived=False)
    if my_accs:
        df = pd.DataFrame(my_accs)[["submit_date", "submit_day", "email", "status", "defect_reason"]]
        st.dataframe(df, use_container_width=True)
        my_txt = "\n".join(df["email"].tolist())
        st.code(my_txt, language=None)
        c1, c2 = st.columns(2)
        with c1:
            st.download_button("📄 Download TXT", data=my_txt, file_name="my_accounts.txt", mime="text/plain")
        with c2:
            st.download_button("📊 Download CSV", data=df.to_csv(index=False), file_name="my_accounts.csv", mime="text/csv")
    else:
        st.caption("Koi active account pending nahi hai.")

with t_payout:
    st.subheader("Apna Payout Account Save Karein")
    method = st.selectbox("Method", ["JazzCash", "EasyPaisa", "Bank IBAN", "USDT (TRC20)"], index=0)
    acc_no = st.text_input("Account Number / IBAN / Wallet", value=user.get("payout_account", ""))
    wa = st.text_input("WhatsApp Number", value=user.get("whatsapp", ""))
    if st.button("Save Payout Profile", type="primary"):
        db.update_payout_profile(tid, method, acc_no, wa)
        user["payout_method"] = method
        user["payout_account"] = acc_no
        user["whatsapp"] = wa
        st.success("Payout profile save ho gaya!")
