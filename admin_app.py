import re
import streamlit as st
import pandas as pd
from datetime import datetime
import db
import ocr_extractor

st.set_page_config(page_title="Admin Panel | Ahmad Earn Hub", page_icon="🛡️", layout="wide")

# ---------- ADMIN THEME (VISUAL ONLY) ----------
st.markdown(
    """
    <style>
    :root {
        --admin-bg: #0b1220;
        --admin-panel: #111c2e;
        --admin-line: #26364d;
        --admin-text: #e8eef8;
        --admin-muted: #9aabc2;
        --admin-blue: #3988ff;
        --admin-mint: #36d6ad;
    }
    .stApp {
        background: radial-gradient(ellipse at 12% 0%, #172944 0%, #0b1424 43%, #09111e 100%);
        color: var(--admin-text);
    }
    [data-testid="stHeader"] { background: rgba(11, 18, 32, .9); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101d31 0%, #0d1728 100%);
        border-right: 1px solid var(--admin-line);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label { color: #c5d2e5; }
    h1, h2, h3, h4 { color: #f1f5fc !important; letter-spacing: -.025em; }
    p, label, [data-testid="stCaptionContainer"] { color: #c1cde0; }
    [data-testid="stTabs"] [role="tablist"] {
        gap: .45rem; border-bottom: 1px solid var(--admin-line);
    }
    [data-testid="stTabs"] button[role="tab"] {
        border-radius: 10px 10px 0 0; padding: .65rem 1rem;
        color: #aabbd2; font-weight: 650;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #8fc0ff; background: #172944;
        border-bottom: 3px solid var(--admin-blue);
    }
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px; border: 1px solid #3988ff;
        background: linear-gradient(135deg, #347fe8, #245fc1);
        color: white; font-weight: 650; min-height: 2.65rem;
        box-shadow: 0 4px 14px rgba(40, 112, 220, .2);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #67a5ff; background: #286dcc; color: white;
    }
    [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    [data-testid="stNumberInput"] input {
        color: #edf4ff; border-radius: 9px; border-color: #344760;
        background: #142238;
    }
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder { color: #8295ae; }
    [data-testid="stExpander"] {
        border: 1px solid var(--admin-line); border-radius: 12px;
        background: rgba(17, 28, 46, .82);
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #14243a, #101c2e);
        border: 1px solid var(--admin-line); border-radius: 12px; padding: 14px;
    }
    [data-testid="stMetricLabel"] { color: #a9bbd3 !important; }
    [data-testid="stMetricValue"] { color: #f3f7ff !important; }
    [data-testid="stDataFrame"] { border: 1px solid var(--admin-line); border-radius: 12px; overflow: hidden; }
    [data-testid="stAlert"] { border-radius: 12px; }
    hr { border-color: var(--admin-line); }
    
    /* Full admin UI skin: all controls and surfaces */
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
        border: 1px solid #3988ff !important;
        background: linear-gradient(135deg, #3988ff 0%, #245fc1 100%) !important;
        color: #fff !important; font-weight: 700 !important;
        transition: all .18s ease; box-shadow: 0 4px 14px rgba(40,112,220,.2);
    }
    .stButton > button:hover, .stDownloadButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stPopover"] button:hover {
        background: linear-gradient(135deg, #286dcc, #1d4e9d) !important;
        border-color: #67a5ff !important; transform: translateY(-1px);
    }
    .stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
        outline: 3px solid rgba(103,165,255,.28) !important; outline-offset: 2px;
    }
    .stButton > button:disabled, .stDownloadButton > button:disabled {
        background: #344760 !important; color: #9aabc2 !important;
        border-color: #344760 !important; box-shadow: none;
    }
    input, textarea, [data-baseweb="select"] > div,
    [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input {
        border-radius: 10px !important; border-color: #344760 !important;
        background: #142238 !important; color: #edf4ff !important;
    }
    input:focus, textarea:focus, [data-baseweb="select"] > div:focus-within {
        border-color: #3988ff !important; box-shadow: 0 0 0 2px rgba(57,136,255,.16) !important;
    }
    [data-testid="stFileUploader"] section {
        background: #142238; border: 1px dashed #4c6688; border-radius: 12px;
    }
    [data-testid="stFileUploader"] button {
        background: #1c3555 !important; color: #b9d6ff !important;
        border: 1px solid #3a5c86 !important; border-radius: 8px !important;
    }
    [data-testid="stCheckbox"] label, [data-testid="stRadio"] label {
        color: #d2deef !important;
    }
    [data-testid="stCheckbox"] input:checked + div,
    [data-testid="stRadio"] input:checked + div { background: #3988ff !important; border-color: #3988ff !important; }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid #26364d !important; border-radius: 12px !important;
        background: #111c2e; overflow: hidden;
    }
    [data-testid="stCode"], pre {
        border: 1px solid #26364d !important; border-radius: 10px !important;
        background: #101c2e !important; color: #dce8fa !important;
    }
    [data-testid="stAlert"] { border: 1px solid #344760; }
    [data-testid="stExpander"] summary { color: #e8eef8; font-weight: 650; }
    [data-testid="stMetric"] { background: linear-gradient(145deg, #14243a, #101c2e); border: 1px solid #26364d; }
    [data-testid="stMetricLabel"] { color: #a9bbd3 !important; }
    [data-testid="stMetricValue"] { color: #f3f7ff !important; }
    a { color: #8fc0ff !important; }
    ::selection { background: #294e7b; color: #fff; }

    </style>
    """,
    unsafe_allow_html=True,
)



@st.cache_resource
def setup_db():
    db.init_db()
    return True


setup_db()

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


def parse_bad_emails_with_reasons(raw_text: str, default_reason: str) -> dict:
    result = {}
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = EMAIL_RE.search(line)
        if not m:
            continue
        em = m.group(0).lower()
        rest = line[m.end():].strip()
        rest = re.sub(r"^[\s:\|\-,;—–]+", "", rest).strip()
        reason = rest if rest else default_reason
        result[em] = reason
    return result


if "admin_user" not in st.session_state:
    st.session_state.admin_user = None

if not st.session_state.admin_user:
    saved_token = st.query_params.get("session")
    if saved_token:
        restored = db.get_user_by_token(saved_token, required_role="admin")
        if restored:
            st.session_state.admin_user = restored

# ---------- ADMIN LOGIN ----------
if not st.session_state.admin_user:
    st.title("🛡️ Ahmad Earn Hub — Admin Master Panel")
    email = st.text_input("Admin Email", value="admin@sellerhub.pro")
    password = st.text_input("Admin Password", type="password")
    if st.button("Admin Login", type="primary"):
        user = db.authenticate(email, password, required_role="admin")
        if user:
            token = db.create_session_token(user["tenant_id"])
            st.query_params["session"] = token
            st.session_state.admin_user = user
            st.rerun()
        else:
            st.error("Sirf Admin credentials allow hain.")
    st.stop()

# ---------- LOGGED IN ADMIN ----------
with st.sidebar:
    st.markdown("### 🛡️ Master Admin")
    if st.button("Logout"):
        db.delete_session_token(st.query_params.get("session", ""))
        st.query_params.clear()
        st.session_state.admin_user = None
        st.rerun()

st.title("Admin Control Center")
sellers = db.get_all_sellers()
dates = db.get_available_dates()

t_dispatch, t_sellers, t_history = st.tabs([
    "🚀 Bulk Defect Report & Auto-Dispatch (OCR)",
    "👥 Sellers, Copy/Download & Delete",
    "🗂️ All Accounts & History"
])

with t_dispatch:
    st.subheader("Bulk Bad Accounts Matcher (Date & Day Wise)")
    if not dates:
        st.info("Abhi kisi seller ne accounts upload nahi kiye.")
    else:
        target_date = st.selectbox("Select Date to Dispatch Report", dates, index=0)
        default_reason = st.selectbox(
            "Default Defect Reason (agar kisi email ke samne alag wajah na likhi ho)",
            ["Verify Required", "Phone Number Required", "Disabled / Banned", "Wrong Password"]
        )

        st.markdown("##### Option A: Client ki Screenshot Upload Karein (OCR)")
        adm_ocr = st.file_uploader("Upload Bad Accounts Image", type=["png", "jpg", "jpeg", "webp"])
        bad_text = ""
        if adm_ocr:
            with st.spinner("Image scan ho rahi hai..."):
                raw = ocr_extractor.extract_text_from_image(adm_ocr)
                ems = ocr_extractor.extract_emails_only(raw)
                if ems:
                    bad_text = "\n".join(ems)
                    st.success(f"{len(ems)} bad emails screenshot se nikal aayi hain!")

        st.markdown("##### Option B: Bad Emails Paste Karein (Har email ke samne alag wajah likh sakte hain)")
        st.caption("Format example:\n`email1@gmail.com | Verify Required`\n`email2@gmail.com | Wrong Password`")
        bad_input = st.text_area("Bad / Returned Emails List", value=bad_text, height=180)

        if st.button("Match & Auto-Dispatch Reports to All Sellers", type="primary"):
            bad_map = parse_bad_emails_with_reasons(bad_input, default_reason)
            results = db.dispatch_bulk_report(bad_map, default_reason, target_date)
            if results:
                st.success(f"{len(results)} sellers ko reports dispatch ho gayi hain!")
                st.dataframe(pd.DataFrame(results), use_container_width=True)
            else:
                st.warning("Is date par koi active seller accounts nahi mile.")

with t_sellers:
    st.subheader("Manage Sellers, Custom Rates & Delete Seller")
    if sellers:
        s_map = {f"{s['name']} ({s['tenant_id']})": s for s in sellers}
        selected_label = st.selectbox("Select Specific Seller", list(s_map.keys()))
        sel = s_map[selected_label]

        c1, c2, c3 = st.columns(3)
        c1.metric("Custom Rate (PKR)", sel["custom_rate"])
        c2.metric("Payout Method", sel["payout_method"] or "Not set")
        c3.metric("Account / IBAN", sel["payout_account"] or "Not set")

        col_r, col_d = st.columns([2, 1])
        with col_r:
            new_rate = st.number_input("Update Rate (PKR)", min_value=0.0, value=float(sel["custom_rate"]), step=10.0)
            if st.button("Save Seller Rate"):
                db.update_seller_rate(sel["tenant_id"], new_rate)
                st.success("Rate update ho gaya!")
                st.rerun()

        with col_d:
            st.markdown("#### ⚠️ Delete Seller")
            confirm_del = st.checkbox(f"Confirm delete {sel['name']} & all data", key=f"chk_del_{sel['tenant_id']}")
            if st.button("🗑️ Delete Seller Permanently", disabled=not confirm_del):
                db.delete_seller_completely(sel["tenant_id"])
                st.success(f"{sel['name']} ka account aur sara data delete ho gaya!")
                st.rerun()

        st.markdown("#### Is Seller ke Accounts")
        s_accs = db.get_accounts(tenant_id=sel["tenant_id"], include_archived=True)
        if s_accs:
            df_s = pd.DataFrame(s_accs)[["submit_date", "submit_day", "email", "status", "defect_reason"]]
            st.dataframe(df_s, use_container_width=True)

            emails_txt = "\n".join(df_s["email"].tolist())
            st.markdown("##### 📋 Single-Click Copy (Top-right Copy icon click karein)")
            st.code(emails_txt, language=None)

            dl1, dl2 = st.columns(2)
            with dl1:
                st.download_button(
                    "📄 Download Emails (TXT / Notepad)",
                    data=emails_txt,
                    file_name=f"{sel['name'].replace(' ', '_')}_emails.txt",
                    mime="text/plain"
                )
            with dl2:
                st.download_button(
                    "📊 Download Full Report (CSV)",
                    data=df_s.to_csv(index=False),
                    file_name=f"{sel['name'].replace(' ', '_')}_accounts.csv",
                    mime="text/csv"
                )
        else:
            st.caption("Is seller ne abhi tak koi accounts upload nahi kiye.")
    else:
        st.info("Abhi koi seller registered nahi hai.")

with t_history:
    st.subheader("Complete Database History (Date Filter)")
    f_date = st.selectbox("Filter by Date", ["ALL"] + dates)
    all_accs = db.get_accounts(submit_date=f_date, include_archived=True)
    if all_accs:
        df_all = pd.DataFrame(all_accs)[["submit_date", "submit_day", "seller_name", "email", "status", "defect_reason"]]
        st.dataframe(df_all, use_container_width=True)

        all_emails_txt = "\n".join(df_all["email"].tolist())
        st.markdown("##### 📋 Single-Click Copy All Filtered Emails")
        st.code(all_emails_txt, language=None)

        b1, b2, b3 = st.columns(3)
        with b1:
            st.download_button(
                "📄 Download TXT",
                data=all_emails_txt,
                file_name=f"ahmad_earn_{f_date}.txt",
                mime="text/plain"
            )
        with b2:
            st.download_button(
                "📊 Download CSV",
                data=df_all.to_csv(index=False),
                file_name=f"ahmad_earn_{f_date}.csv",
                mime="text/csv"
            )
        with b3:
            confirm_date_del = st.checkbox(f"Confirm delete records for {f_date}", key=f"del_dt_{f_date}")
            if st.button("🗑️ Delete Filtered Records", disabled=not confirm_date_del):
                db.delete_records_by_date(f_date)
                st.success(f"{f_date} ka record delete ho gaya!")
                st.rerun()
    else:
        st.info("Koi record nahi mila.")

    st.subheader("Dispatched Reports History")
    all_reps = db.get_reports(report_date=f_date)
    if all_reps:
        st.dataframe(pd.DataFrame(all_reps)[["report_date", "report_day", "seller_name", "total_count", "good_count", "bad_count", "payout_amount", "status"]], use_container_width=True)
