import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
PKT = ZoneInfo("Asia/Karachi")

import db
import ocr_extractor

st.set_page_config(page_title="Seller Portal | Ahmad Earn Hub", page_icon="📦", layout="wide")

# ---------- MODERN EMERALD SELLER UI ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root{--bg:#f5f8f6;--surface:#fff;--ink:#18352c;--muted:#71847b;--green:#087f5b;--green2:#0ba879;--line:#e3ece6;--mint:#e8f6ee}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#f5f8f6;color:var(--ink)}
[data-testid="stHeader"]{background:rgba(245,248,246,.92)}
[data-testid="stMainBlockContainer"]{max-width:1500px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--line)}
[data-testid="stSidebar"]>div{padding-top:1.4rem}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] label{color:#456157}
h1,h2,h3,h4{color:#18352c!important;letter-spacing:-.035em}
h1{font-size:2rem!important;font-weight:800!important}
h2{font-size:1.45rem!important;font-weight:750!important}
h3{font-size:1.1rem!important;font-weight:700!important}
p,[data-testid="stCaptionContainer"]{color:#687d73}
.block-container{padding-left:2.2rem;padding-right:2.2rem}
[data-testid="stMetric"]{background:#fff;border:1px solid #e3ece6;border-radius:16px;padding:18px 20px;box-shadow:0 5px 18px rgba(25,70,48,.035)}
[data-testid="stMetricLabel"]{color:#71847b!important;font-weight:600}
[data-testid="stMetricValue"]{color:#18352c!important;font-weight:800}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stPopover"] button{position:relative;border:1px solid #087f5b!important;border-radius:12px!important;background:linear-gradient(135deg,#0ba879 0%,#087653 100%)!important;color:#fff!important;font-weight:700!important;letter-spacing:.01em;min-height:2.85rem;padding:.58rem 1.15rem!important;box-shadow:0 5px 12px rgba(8,127,91,.15),inset 0 1px 0 rgba(255,255,255,.18)!important;transition:background .18s ease,border-color .18s ease,box-shadow .18s ease,transform .18s ease!important}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"] button:hover,[data-testid="stPopover"] button:hover{background:linear-gradient(135deg,#09966d 0%,#066448 100%)!important;border-color:#066448!important;box-shadow:0 8px 18px rgba(8,127,91,.22),inset 0 1px 0 rgba(255,255,255,.16)!important;transform:translateY(-2px)}
.stButton>button:active,.stDownloadButton>button:active,[data-testid="stFormSubmitButton"] button:active{transform:translateY(0)!important;box-shadow:0 2px 6px rgba(8,127,91,.16)!important}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,[data-testid="stFormSubmitButton"] button:focus-visible{outline:3px solid rgba(11,168,121,.25)!important;outline-offset:2px}
.stButton>button:disabled,.stDownloadButton>button:disabled,[data-testid="stFormSubmitButton"] button:disabled{background:#d6e5dc!important;border-color:#c5d9ce!important;color:#789184!important;box-shadow:none!important;transform:none!important;cursor:not-allowed!important}
input,textarea,[data-baseweb="select"]>div{border:1px solid #d6e4db!important;border-radius:10px!important;background:#fff!important;color:#18352c!important}
input:focus,textarea:focus,[data-baseweb="select"]>div:focus-within{border-color:#0ba879!important;box-shadow:0 0 0 2px rgba(11,168,121,.12)!important}
[data-testid="stFileUploader"] section{background:#f8fcf9;border:1px dashed #a8cbb6;border-radius:14px}
[data-testid="stFileUploader"] button{background:#e8f6ee!important;color:#087f5b!important;border:1px solid #c9e4d3!important;border-radius:9px!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid #e3ece6;border-radius:14px;overflow:hidden;background:#fff}
[data-testid="stExpander"]{border:1px solid #e3ece6;border-radius:13px;background:#fff}
[data-testid="stExpander"] summary{font-weight:650;color:#24483b}
[data-testid="stAlert"]{border-radius:12px}
[data-testid="stCode"],pre{border:1px solid #e3ece6!important;border-radius:12px!important;background:#f0f7f2!important}
hr{border-color:#e3ece6}
a{color:#087f5b!important}
[data-testid="stRadio"] label{font-weight:600}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:9px 12px;border-radius:10px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#eef8f1}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px!important;border-color:#e3ece6!important}
.eyebrow{font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;color:#0b956b;font-weight:800;margin-bottom:.35rem}
.hero{background:linear-gradient(120deg,#0b654a,#0b956b 62%,#39b987);padding:27px 30px;border-radius:20px;color:#fff;margin:4px 0 22px;box-shadow:0 12px 28px rgba(8,127,91,.14)}
.hero h2{color:#fff!important;margin:0 0 6px!important;font-size:1.65rem!important}
.hero p{color:#e0f7eb!important;margin:0}
.panel{background:#fff;border:1px solid #e3ece6;border-radius:16px;padding:20px 22px;margin:8px 0 18px}
.brand-mark{display:flex;align-items:center;gap:10px;padding:5px 5px 22px}
.brand-icon{width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,#0ba879,#087653);display:flex;align-items:center;justify-content:center;color:white;font-size:22px;font-weight:800}
.brand-name{font-size:17px;font-weight:800;color:#18352c;line-height:1.1}
.brand-sub{font-size:11px;color:#82948b;margin-top:4px}
.small-muted{font-size:12px;color:#71847b}

/* Sidebar navigation + high-contrast button polish */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#ffffff 0%,#f4faf6 100%)!important;box-shadow:5px 0 24px rgba(24,65,45,.045)}
[data-testid="stSidebar"]>div{padding:1.55rem 1rem 1.2rem!important}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] .eyebrow{padding:0 10px;letter-spacing:.16em}
[data-testid="stSidebar"] [data-testid="stRadio"]{background:#f0f7f2;border:1px solid #e0eee5;border-radius:15px;padding:8px;margin:8px 0 14px}
[data-testid="stSidebar"] [data-testid="stRadio"]>label{font-size:0!important;height:0;min-height:0;padding:0!important;margin:0!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{gap:5px}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]{padding:11px 13px!important;border-radius:10px!important;transition:all .18s ease}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:hover{background:#e1f2e7!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"]{background:linear-gradient(110deg,#087f5b,#0ba879)!important;box-shadow:0 5px 12px rgba(8,127,91,.18)}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] *{color:#fff!important;font-weight:750!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:not([aria-checked="true"]) *{color:#365b4a!important;font-weight:650}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]>div:first-child{border-color:#9bbba7!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"]>div:first-child{border-color:#fff!important;background:#fff!important}
[data-testid="stSidebar"] .stButton>button{width:100%;background:#fff!important;color:#087f5b!important;border:1px solid #cfe4d6!important;box-shadow:0 3px 9px rgba(24,65,45,.05)!important}
[data-testid="stSidebar"] .stButton>button:hover{background:#e8f6ee!important;color:#065b42!important;border-color:#9bcdb0!important;transform:translateY(-1px)}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stPopover"] button{color:#fff!important}
.stButton>button *, .stDownloadButton>button *,[data-testid="stFormSubmitButton"] button *,[data-testid="stPopover"] button *{color:#fff!important; -webkit-text-fill-color:#fff!important}
.stButton>button p,.stDownloadButton>button p,[data-testid="stFormSubmitButton"] button p{color:#fff!important}

</style>
""", unsafe_allow_html=True)

def brand():
    st.markdown('<div class="brand-mark"><div class="brand-icon">A</div><div><div class="brand-name">Ahmad Earn Hub</div><div class="brand-sub">SELLER WORKSPACE</div></div></div>', unsafe_allow_html=True)

# Deployment sync marker: ensures Streamlit Cloud rebuilds with the DB self-healing migration in db.py.
@st.cache_resource
def setup_db():
    db.init_db()
    return True

setup_db()


def build_receipt_pdf(report, seller):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("AHMAD EARN HUB — PAYMENT RECEIPT", styles["Title"]),
        Spacer(1, 12),
        Paragraph(f'Seller: {seller.get("name", "Seller")}', styles["Normal"]),
        Paragraph(f'Receipt / Report ID: #{report["id"]}', styles["Normal"]),
        Paragraph(f'Date: {report["report_date"]} ({report["report_day"]})', styles["Normal"]),
        Spacer(1, 16),
    ]
    data = [
        ["Description", "Details"],
        ["Total submitted accounts", str(report["total_count"])],
        ["Good / approved accounts", str(report["good_count"])],
        ["Returned accounts", str(report["bad_count"])],
        ["Rate per good account", f'PKR {float(report["rate_applied"]):,.2f}'],
        ["Earned amount", f'PKR {float(report["payout_amount"]):,.2f}'],
        ["Payment status", str(report.get("payout_status", "unpaid")).replace("_", " ").title()],
    ]
    table = Table(data, colWidths=[270, 190])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#087f5b")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), 0.5, colors.HexColor("#d8e5dc")),
        ("BACKGROUND", (0,1), (-1,-1), colors.HexColor("#f5faf6")),
        ("PADDING", (0,0), (-1,-1), 9),
        ("ALIGN", (1,1), (1,-1), "RIGHT"),
    ]))
    story.extend([table, Spacer(1, 18), Paragraph("This receipt records the amount earned for approved accounts. Payment is complete only when the status is marked Paid by admin.", styles["BodyText"])])
    doc.build(story)
    return buffer.getvalue()


if "seller_user" not in st.session_state:
    st.session_state.seller_user = None
if not st.session_state.seller_user:
    saved_token = st.query_params.get("session")
    if saved_token:
        restored = db.get_user_by_token(saved_token, required_role="seller")
        if restored:
            st.session_state.seller_user = restored

# ---------- AUTHENTICATION ----------
if not st.session_state.seller_user:
    st.markdown("<div style='height:5vh'></div>", unsafe_allow_html=True)
    left, center, right = st.columns([1,1.35,1])
    with center:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        brand()
        st.markdown("## Welcome to your workspace")
        st.caption("Sign in to manage submissions, review reports and update your payout details.")
        tab_login, tab_signup = st.tabs(["Sign in", "Create account"])
        with tab_login:
            email = st.text_input("Email address", key="s_login_email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", key="s_login_pw", placeholder="Enter your password")
            if st.button("Sign in to dashboard", type="primary", use_container_width=True):
                user = db.authenticate(email, password, required_role="seller")
                if user:
                    token = db.create_session_token(user["tenant_id"])
                    st.query_params["session"] = token
                    st.session_state.seller_user = user
                    st.rerun()
                else:
                    st.error("Email ya password ghalat hai (ya ye account delete/disabled ho chuka hai).")
        with tab_signup:
            name = st.text_input("Full name", placeholder="Your full name")
            r_email = st.text_input("Email address", key="s_reg_email", placeholder="you@example.com")
            r_wa = st.text_input("WhatsApp number (required, country code ke sath)", placeholder="923001234567")
            r_pw = st.text_input("Create password", type="password", key="s_reg_pw")
            if st.button("Create seller account", type="primary", use_container_width=True):
                if name and r_email and r_wa and r_pw:
                    ok, msg = db.register_seller(name, r_email, r_pw, r_wa)
                    if ok: st.success(msg)
                    else: st.error(msg)
                else:
                    st.warning("Name, email, WhatsApp number aur password — sab fields required hain.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ---------- SELLER WORKSPACE ----------
user = st.session_state.seller_user
tid = user["tenant_id"]
today_str = datetime.now(PKT).strftime("%Y-%m-%d")
today_day = datetime.now(PKT).strftime("%A")
all_accounts = db.get_accounts(tenant_id=tid, include_archived=True)
active_accounts = db.get_accounts(tenant_id=tid, include_archived=False)
reports = db.get_reports(tenant_id=tid)
pending_count = sum(1 for a in active_accounts if a["status"] == "pending")
good_count = sum(1 for a in all_accounts if a["status"] == "good")
returned_count = sum(1 for a in all_accounts if a["status"] == "returned")
total_count = len(all_accounts)
latest_payout = reports[0]["payout_amount"] if reports else 0

if "seller_nav_jump" in st.session_state:
    st.session_state["seller_nav"] = st.session_state.pop("seller_nav_jump")
with st.sidebar:
    brand()
    st.markdown('<div class="eyebrow">MENU</div>', unsafe_allow_html=True)
    page = st.radio("Seller navigation", ["Overview", "Upload Accounts", "Reports & History", "Payout Requests", "Chat with Admin", "Payout Profile"], key="seller_nav", label_visibility="collapsed")
    st.markdown("---")
    st.markdown(f"**👤 {user['name']}**")
    st.caption(f"Seller ID · {tid}")
    st.caption(f"Rate · PKR {user['custom_rate']} / account")
    st.markdown("---")
    if st.button("↪ Log out", use_container_width=True):
        db.delete_session_token(st.query_params.get("session", ""))
        st.query_params.clear()
        st.session_state.seller_user = None
        st.rerun()

st.markdown('<div class="eyebrow">SELLER PORTAL / WORKSPACE</div>', unsafe_allow_html=True)
head_l, head_r = st.columns([3,1])
with head_l:
    st.title("Seller Dashboard")
    st.caption(f"Welcome back, {user['name']} — manage your account submissions and earnings.")
with head_r:
    st.markdown(f"<div style='text-align:right;padding-top:16px;color:#71847b;font-size:13px'>📅 {today_str}<br><b style='color:#18352c'>{today_day}</b></div>", unsafe_allow_html=True)

if page == "Overview":
    st.markdown(f'<div class="hero"><h2>Good to see you, {user["name"].split()[0]} 👋</h2><p>Your seller workspace at a glance. Upload accounts, follow report status and keep payout details up to date.</p></div>', unsafe_allow_html=True)
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Total submitted", total_count, help="All accounts submitted, including archived.")
    m2.metric("Awaiting review", pending_count)
    m3.metric("Approved accounts", good_count)
    m4.metric("Returned accounts", returned_count)
    st.markdown("### Your workspace")
    c1,c2 = st.columns([1.25,1])
    with c1:
        st.markdown('<div class="panel"><div class="eyebrow">RECENT REPORTS</div><h3>Latest activity</h3>', unsafe_allow_html=True)
        if reports:
            recent = pd.DataFrame(reports[:5])[["report_date","total_count","good_count","bad_count","payout_amount","status"]]
            st.dataframe(recent, use_container_width=True, hide_index=True)
        else:
            st.info("Abhi koi report nahi aayi.")
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="panel"><div class="eyebrow">PAYOUT SNAPSHOT</div><h3>Latest payout</h3>', unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:30px;font-weight:800;color:#087f5b;margin:12px 0'>PKR {latest_payout:,.2f}</div>", unsafe_allow_html=True)
        st.caption("Most recent dispatched report")
        st.markdown(f"<div style='border-top:1px solid #e3ece6;padding-top:12px;margin-top:14px'><b>Payment method</b><br>{user.get('payout_method') or 'Not set'}<br><br><b>Account</b><br>{user.get('payout_account') or 'Not set'}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("### Quick actions")
    q1,q2,q3 = st.columns(3)
    with q1:
        if st.button("＋ Upload new accounts", use_container_width=True):
            st.session_state["seller_nav_jump"] = "Upload Accounts"
            st.rerun()
    with q2:
        if st.button("View reports →", use_container_width=True):
            st.session_state["seller_nav_jump"] = "Reports & History"
            st.rerun()
    with q3:
        if st.button("Update payout details →", use_container_width=True):
            st.session_state["seller_nav_jump"] = "Payout Profile"
            st.rerun()

elif page == "Upload Accounts":
    st.markdown('<div class="hero"><h2>Upload accounts</h2><p>Submit account details using an image or paste the list directly. Each submission is saved against today’s date.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("### Submission date")
    st.info(f"Aaj ki Date & Day: **{today_str} ({today_day})** — Har submission is date ke sath save hogi.")
    st.markdown("### Upload screenshot")
    ocr_file = st.file_uploader("Upload Screenshot / Photo (OCR se emails nikalein)", type=["png","jpg","jpeg","webp"])
    extracted_text = ""
    if ocr_file:
        with st.spinner("OCR scan chal raha hai..."):
            extracted_text = ocr_extractor.extract_text_from_image(ocr_file)
            emails_found = ocr_extractor.parse_account_lines(extracted_text)
            if emails_found:
                extracted_text = "\n".join([f"{e}:{p}" if p else e for e,p in emails_found])
                st.success(f"{len(emails_found)} accounts screenshot se extract ho gaye!")
            else:
                st.warning("Image se koi email nahi mili. Saaf screenshot upload karein.")
    st.markdown("### Or paste account details")
    raw_input = st.text_area("Paste Accounts (email:password ya sirf email, ek line par ek)", value=extracted_text, height=220, placeholder="email@example.com:password")
    if st.button("Submit today's accounts", type="primary"):
        parsed = ocr_extractor.parse_account_lines(raw_input)
        if not parsed:
            st.warning("Koi valid email nahi mili.")
        else:
            added, skipped = db.add_accounts(tid, parsed, today_str)
            if added:
                assigned_order = db.get_latest_submission_order(tid, today_str)
                st.success(f"Submission processed successfully. {added} account records saved.")
                if assigned_order:
                    st.info(f"Your Order Number: #{assigned_order} — please keep this number for your records.")
            else:
                st.warning("No new account records were saved. If this date's report is already finalized, contact Admin before submitting further accounts.")
    st.markdown("</div>", unsafe_allow_html=True)

elif page == "Reports & History":
    st.markdown('<div class="hero"><h2>Reports & history</h2><p>Review dispatched reports, returned accounts and your active submitted account list.</p></div>', unsafe_allow_html=True)
    st.markdown("### Reports shared by Admin")
    broadcast_reports = db.get_seller_broadcast_reports(tid)
    if broadcast_reports:
        for br in broadcast_reports:
            with st.expander(f'{br["report_date"]} ({br["report_day"]}) · {br["status_filter"]} · {br["account_count"]} accounts'):
                st.caption(f'Sent: {br["created_at"]}')
                st.code(br.get("account_lines") or "No account details", language=None)
                st.download_button(
                    "Download account report (TXT)",
                    data=br.get("account_lines") or "",
                    file_name=f'account_report_{br["report_date"]}_{br["id"]}.txt',
                    mime="text/plain",
                    key=f'seller_broadcast_download_{br["id"]}'
                )
    else:
        st.info("Abhi Admin ki taraf se koi additional account report share nahi hui.")

    st.markdown("### Dispatched reports")
    if reports:
        for r in reports:
            badge = "✅ All Good" if r["status"] == "all_good" else "⚠️ Defects Returned"
            with st.expander(f'{r["report_date"]} ({r["report_day"]}) — {badge} | Payout: PKR {r["payout_amount"]}'):
                st.write(r["message"])
                payout_state = (r.get("payout_status") or "unpaid").replace("_", " ").title()
                st.caption(f'Payment status: {payout_state} · Earned: PKR {float(r["payout_amount"]):,.2f}')
                st.download_button(
                    "🧾 Download payment receipt (PDF)",
                    data=build_receipt_pdf(r, user),
                    file_name=f'payment_receipt_{r["report_date"]}_{r["id"]}.pdf',
                    mime="application/pdf",
                    key=f'receipt_pdf_{r["id"]}'
                )
                report_lists = db.get_report_account_lists(tid, r["report_date"])
                good_emails = report_lists["good_emails"]
                if good_emails:
                    good_text = "\n".join(good_emails)
                    st.markdown(f"**Good / Approved Accounts ({len(good_emails)}):**")
                    st.code(good_text, language=None)
                    st.download_button("📄 Download Good List (TXT)", data=good_text, file_name=f'good_{r["report_date"]}.txt', mime="text/plain", key=f'dl_good_{r["id"]}')
                bad_lines = report_lists["bad_lines"]
                if bad_lines:
                    bad_text = "\n".join(bad_lines)
                    st.markdown("**Returned / Bad Emails (with Reason):**")
                    st.code(bad_text, language=None)
                    st.download_button("📄 Download Returned List (TXT)", data=bad_text, file_name=f'returned_{r["report_date"]}.txt', mime="text/plain", key=f'dl_bad_{r["id"]}')
                if st.button("Clear Today's View (Save to Admin History)", key=f'arch_{r["id"]}'):
                    db.archive_seller_day(tid, r["report_date"])
                    st.success("Report clear ho gayi aur Admin History mein safe ho gayi!")
                    st.rerun()
    else:
        st.info("Abhi koi report nahi aayi.")
    st.markdown("### Active uploaded accounts")
    if active_accounts:
        df = pd.DataFrame(active_accounts)[["submit_date","submit_day","email","status","defect_reason"]]
        st.dataframe(df, use_container_width=True, hide_index=True)
        my_txt = "\n".join(df["email"].tolist())
        st.code(my_txt, language=None)
        c1,c2 = st.columns(2)
        with c1: st.download_button("📄 Download TXT", data=my_txt, file_name="my_accounts.txt", mime="text/plain")
        with c2: st.download_button("📊 Download CSV", data=df.to_csv(index=False), file_name="my_accounts.csv", mime="text/csv")
    else:
        st.caption("Koi active account pending nahi hai.")

elif page == "Payout Requests":
    st.markdown('<div class="hero"><h2>Payout requests</h2><p>Request payment for your approved account earnings and track verification.</p></div>', unsafe_allow_html=True)
    summary = db.get_payout_summary(tid)
    p1,p2,p3 = st.columns(3)
    p1.metric("Available to request", f'PKR {summary["available_amount"]:,.2f}')
    p2.metric("Under request / review", f'PKR {summary["requested_amount"]:,.2f}')
    p3.metric("Total paid", f'PKR {summary["paid_amount"]:,.2f}')
    if not user.get("payout_account"):
        st.warning("Payout request se pehle Payout Profile mein apna payment method aur account / wallet save karein.")
    elif summary["available_amount"] > 0:
        st.info("Request submit hone ke baad admin verification aur payment ke liye TAT 24 hours hai.")
        if st.button("Request payout", type="primary"):
            ok, msg = db.create_payout_request(tid)
            st.success(msg) if ok else st.warning(msg)
            st.rerun()
    else:
        st.caption("Filhal koi new unpaid balance available nahi. Nayi approved report ke baad request kar sakte hain.")
    st.markdown("### Your payout request history")
    payout_requests = db.get_payout_requests(tenant_id=tid)
    if payout_requests:
        df_payout = pd.DataFrame(payout_requests)[["id","amount","status","created_at","verified_at","paid_at","admin_note"]]
        st.dataframe(df_payout, use_container_width=True, hide_index=True)
        for req in payout_requests:
            if req["status"] == "pending":
                deadline = datetime.strptime(req["created_at"], "%Y-%m-%d %H:%M:%S") + timedelta(hours=24)
                st.warning(f'Request #{req["id"]}: Pending admin verification. 24-hour TAT deadline: {deadline.strftime("%Y-%m-%d %H:%M")}.')
            elif req["status"] == "verified":
                st.info(f'Request #{req["id"]}: Verified. Payment is awaiting completion.')
            else:
                st.success(f'Request #{req["id"]}: Paid on {req.get("paid_at") or "—"}.')
    else:
        st.caption("Abhi tak koi payout request submit nahi ki.")
elif page == "Chat with Admin":
    st.markdown('<div class="hero"><h2>Chat with Admin</h2><p>Ask questions about submitted accounts, returned accounts, payments or any other matter.</p></div>', unsafe_allow_html=True)
    st.caption("Your conversation is private and visible only to you and the admin team.")
    messages = db.get_seller_chat_messages(tid)
    if not messages:
        st.info("Abhi conversation start nahi hui. Neeche apna pehla message bhejein.")
    for message in messages:
        is_seller = message["sender_role"] == "seller"
        with st.container(border=True):
            left, right = st.columns([4, 1])
            left.markdown(f'**{message["sender_name"]}** · {"You" if is_seller else "Admin"}')
            right.caption(message["created_at"])
            st.write(message["message"])
    with st.form("seller_admin_chat_form", clear_on_submit=True):
        seller_message = st.text_area("Write a message", height=110, placeholder="Accounts, report, payment ya kisi bhi issue ke baare mein likhein...")
        send_seller_message = st.form_submit_button("Send message to Admin", type="primary")
    if send_seller_message:
        ok, msg = db.send_seller_chat_message(tid, tid, "seller", seller_message)
        st.success(msg) if ok else st.warning(msg)
        if ok:
            st.rerun()

elif page == "Payout Profile":
    st.markdown('<div class="hero"><h2>Payout profile</h2><p>Keep your payment method and contact details up to date.</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.subheader("Apna Payout Account Save Karein")
    method = st.selectbox("Method", ["JazzCash","EasyPaisa","Bank IBAN","USDT (TRC20)"], index=["JazzCash","EasyPaisa","Bank IBAN","USDT (TRC20)"].index(user.get("payout_method")) if user.get("payout_method") in ["JazzCash","EasyPaisa","Bank IBAN","USDT (TRC20)"] else 0)
    acc_no = st.text_input("Account Number / IBAN / Wallet", value=user.get("payout_account",""))
    wa = st.text_input("WhatsApp Number", value=user.get("whatsapp",""))
    if st.button("Save payout profile", type="primary"):
        ok, msg = db.update_payout_profile(tid, method, acc_no, wa)
        if ok:
            user["payout_method"] = method
            user["payout_account"] = acc_no
            user["whatsapp"] = db.normalize_whatsapp(wa)
            st.success(msg)
        else:
            st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)
