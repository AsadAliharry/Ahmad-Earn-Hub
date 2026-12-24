import re
from urllib.parse import quote
import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
PKT = ZoneInfo("Asia/Karachi")

import db
import ocr_extractor

st.set_page_config(page_title="Admin Panel | Ahmad Earn Hub", page_icon="🛡️", layout="wide")

# ---------- PREMIUM MIDNIGHT ADMIN UI ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root{--bg:#0b1220;--surface:#111c2e;--surface2:#16243a;--ink:#e8eef8;--muted:#9aabc2;--blue:#3988ff;--mint:#36d6ad;--line:#26364d}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#0b1220;color:var(--ink)}
[data-testid="stHeader"]{background:rgba(11,18,32,.94)}
[data-testid="stMainBlockContainer"]{max-width:1550px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#101a2b;border-right:1px solid #26364d}
[data-testid="stSidebar"]>div{padding-top:1.4rem}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] label{color:#c5d2e5}
h1,h2,h3,h4{color:#f1f5fc!important;letter-spacing:-.035em}
h1{font-size:2rem!important;font-weight:800!important}
h2{font-size:1.45rem!important;font-weight:750!important}
h3{font-size:1.1rem!important;font-weight:700!important}
p,label,[data-testid="stCaptionContainer"]{color:#b5c4d9}
.block-container{padding-left:2.2rem;padding-right:2.2rem}
[data-testid="stMetric"]{background:linear-gradient(145deg,#16263d,#111c2e);border:1px solid #26364d;border-radius:16px;padding:18px 20px;box-shadow:0 7px 20px rgba(0,0,0,.12)}
[data-testid="stMetricLabel"]{color:#9aabc2!important;font-weight:600}
[data-testid="stMetricValue"]{color:#f3f7ff!important;font-weight:800}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stPopover"] button{position:relative;border:1px solid #3988ff!important;border-radius:12px!important;background:linear-gradient(135deg,#438fff 0%,#245fc1 100%)!important;color:#fff!important;font-weight:700!important;letter-spacing:.01em;min-height:2.85rem;padding:.58rem 1.15rem!important;box-shadow:0 5px 14px rgba(40,112,220,.2),inset 0 1px 0 rgba(255,255,255,.2)!important;transition:background .18s ease,border-color .18s ease,box-shadow .18s ease,transform .18s ease!important}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"] button:hover,[data-testid="stPopover"] button:hover{background:linear-gradient(135deg,#347eea 0%,#1d4f9e 100%)!important;border-color:#70adff!important;box-shadow:0 8px 20px rgba(40,112,220,.28),inset 0 1px 0 rgba(255,255,255,.16)!important;transform:translateY(-2px)}
.stButton>button:active,.stDownloadButton>button:active,[data-testid="stFormSubmitButton"] button:active{transform:translateY(0)!important;box-shadow:0 2px 7px rgba(40,112,220,.2)!important}
.stButton>button:focus-visible,.stDownloadButton>button:focus-visible,[data-testid="stFormSubmitButton"] button:focus-visible{outline:3px solid rgba(90,160,255,.3)!important;outline-offset:2px}
.stButton>button:disabled,.stDownloadButton>button:disabled,[data-testid="stFormSubmitButton"] button:disabled{background:#344760!important;border-color:#405570!important;color:#9aabc2!important;box-shadow:none!important;transform:none!important;cursor:not-allowed!important}
input,textarea,[data-baseweb="select"]>div{border:1px solid #344760!important;border-radius:10px!important;background:#142238!important;color:#edf4ff!important}
input:focus,textarea:focus,[data-baseweb="select"]>div:focus-within{border-color:#3988ff!important;box-shadow:0 0 0 2px rgba(57,136,255,.16)!important}
input::placeholder,textarea::placeholder{color:#8295ae!important}
[data-testid="stFileUploader"] section{background:#142238;border:1px dashed #4c6688;border-radius:14px}
[data-testid="stFileUploader"] button{background:#1c3555!important;color:#b9d6ff!important;border:1px solid #3a5c86!important;border-radius:9px!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid #26364d;border-radius:14px;overflow:hidden;background:#111c2e}
[data-testid="stExpander"]{border:1px solid #26364d;border-radius:13px;background:#111c2e}
[data-testid="stExpander"] summary{font-weight:650;color:#e8eef8}
[data-testid="stAlert"]{border-radius:12px}
[data-testid="stCode"],pre{border:1px solid #26364d!important;border-radius:12px!important;background:#101c2e!important;color:#dce8fa!important}
hr{border-color:#26364d}
a{color:#8fc0ff!important}
[data-testid="stRadio"] label{font-weight:600}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:9px 12px;border-radius:10px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#1a2b43}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px!important;border-color:#26364d!important}
.eyebrow{font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;color:#68a8ff;font-weight:800;margin-bottom:.35rem}
.hero{background:linear-gradient(120deg,#142b49,#1d4d83 60%,#176b75);padding:27px 30px;border-radius:20px;color:#fff;margin:4px 0 22px;box-shadow:0 12px 28px rgba(0,0,0,.18)}
.hero h2{color:#fff!important;margin:0 0 6px!important;font-size:1.65rem!important}
.hero p{color:#d7e8fb!important;margin:0}
.panel{background:#111c2e;border:1px solid #26364d;border-radius:16px;padding:20px 22px;margin:8px 0 18px}
.brand-mark{display:flex;align-items:center;gap:10px;padding:5px 5px 22px}
.brand-icon{width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,#3988ff,#245fc1);display:flex;align-items:center;justify-content:center;color:white;font-size:22px;font-weight:800}
.brand-name{font-size:17px;font-weight:800;color:#f1f5fc;line-height:1.1}
.brand-sub{font-size:11px;color:#9aabc2;margin-top:4px}

/* Sidebar navigation + high-contrast button polish */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#101c30 0%,#0c1626 100%)!important;box-shadow:6px 0 26px rgba(0,0,0,.18)}
[data-testid="stSidebar"]>div{padding:1.55rem 1rem 1.2rem!important}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] .eyebrow{padding:0 10px;letter-spacing:.16em}
[data-testid="stSidebar"] [data-testid="stRadio"]{background:#14243a;border:1px solid #263b56;border-radius:15px;padding:8px;margin:8px 0 14px}
[data-testid="stSidebar"] [data-testid="stRadio"]>label{font-size:0!important;height:0;min-height:0;padding:0!important;margin:0!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{gap:5px}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]{padding:11px 13px!important;border-radius:10px!important;transition:all .18s ease}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:hover{background:#203753!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"]{background:linear-gradient(110deg,#2869c4,#3988ff)!important;box-shadow:0 5px 14px rgba(35,108,214,.24)}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] *{color:#fff!important;font-weight:750!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:not([aria-checked="true"]) *{color:#c5d5e9!important;font-weight:650}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]>div:first-child{border-color:#66809f!important}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"]>div:first-child{border-color:#fff!important;background:#fff!important}
[data-testid="stSidebar"] .stButton>button{width:100%;background:#1b2d45!important;color:#dceaff!important;border:1px solid #3a5270!important;box-shadow:0 3px 10px rgba(0,0,0,.12)!important}
[data-testid="stSidebar"] .stButton>button:hover{background:#263f5e!important;color:#fff!important;border-color:#6b9fe0!important;transform:translateY(-1px)}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stPopover"] button{color:#fff!important}
.stButton>button *, .stDownloadButton>button *,[data-testid="stFormSubmitButton"] button *,[data-testid="stPopover"] button *{color:#fff!important;-webkit-text-fill-color:#fff!important}
.stButton>button p,.stDownloadButton>button p,[data-testid="stFormSubmitButton"] button p{color:#fff!important}

</style>
""", unsafe_allow_html=True)

def brand():
    st.markdown('<div class="brand-mark"><div class="brand-icon">A</div><div><div class="brand-name">Ahmad Earn Hub</div><div class="brand-sub">ADMIN CONTROL</div></div></div>', unsafe_allow_html=True)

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
        if not line: continue
        m = EMAIL_RE.search(line)
        if not m: continue
        em = m.group(0).lower()
        rest = line[m.end():].strip()
        rest = re.sub(r"^[\s:\|\,;—–]+", "", rest).strip()
        result[em] = rest if rest else default_reason
    return result

if "admin_user" not in st.session_state:
    st.session_state.admin_user = None
if not st.session_state.admin_user:
    saved_token = st.query_params.get("session")
    if saved_token:
        restored = db.get_user_by_token(saved_token, required_role="admin")
        if restored: st.session_state.admin_user = restored

# ---------- ADMIN AUTH ----------
if not st.session_state.admin_user:
    st.markdown("<div style='height:7vh'></div>", unsafe_allow_html=True)
    left,center,right = st.columns([1,1.2,1])
    with center:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        brand()
        st.markdown("## Admin sign in")
        st.caption("Secure access to seller operations, reporting and account history.")
        email = st.text_input("Admin email", value="admin@sellerhub.pro")
        password = st.text_input("Admin password", type="password")
        if st.button("Enter admin workspace", type="primary", use_container_width=True):
            user = db.authenticate(email,password,required_role="admin")
            if user:
                token = db.create_session_token(user["tenant_id"])
                st.query_params["session"] = token
                st.session_state.admin_user = user
                st.rerun()
            else: st.error("Sirf Admin credentials allow hain.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ---------- ADMIN WORKSPACE ----------
if "admin_nav_jump" in st.session_state:
    st.session_state["admin_nav"] = st.session_state.pop("admin_nav_jump")
with st.sidebar:
    brand()
    st.markdown('<div class="eyebrow">MANAGEMENT</div>', unsafe_allow_html=True)
    page = st.radio("Admin navigation", ["Overview","Bulk Dispatch","Seller Management","Duplicate Mails","Payout Requests","Database History","Seller Chat","Admin Reports"], key="admin_nav", label_visibility="collapsed")
    st.markdown("---")
    st.markdown(f"**🛡️ {st.session_state.admin_user['name']}**")
    st.caption("Administrator access")
    st.markdown("---")
    if st.button("↪ Log out", use_container_width=True):
        db.delete_session_token(st.query_params.get("session",""))
        st.query_params.clear()
        st.session_state.admin_user = None
        st.rerun()

sellers = db.get_all_sellers()
dates = db.get_available_dates()
all_accounts = db.get_accounts(include_archived=True, admin_view=True)
all_reports = db.get_reports()
today_str = datetime.now(PKT).strftime("%Y-%m-%d")
today_accounts = db.get_accounts(submit_date=today_str, include_archived=True, admin_view=True)
unreviewed_duplicates = db.get_duplicate_events(unreviewed_only=True)
my_admin_reports = db.get_admin_reports(st.session_state.admin_user["tenant_id"])
unread_admin_reports = sum(
    1 for report in my_admin_reports
    if report["recipient_tenant_id"] == st.session_state.admin_user["tenant_id"] and not report.get("read_at")
)
if unread_admin_reports:
    st.info(f"📨 You have {unread_admin_reports} unread internal report(s) from another admin.")

st.markdown('<div class="eyebrow">ADMIN PORTAL / CONTROL CENTER</div>', unsafe_allow_html=True)
head_l,head_r = st.columns([3,1])
with head_l:
    st.title("Admin Control Center")
    st.caption("Monitor seller activity, dispatch reports and manage the complete account database.")
with head_r:
    st.markdown(f"<div style='text-align:right;padding-top:10px;color:#9aabc2;font-size:13px'>📅 {today_str}<br><b style='color:#e8eef8'>System overview</b></div>",unsafe_allow_html=True)
    with st.popover(f"🔔 Notifications ({len(unreviewed_duplicates)})", use_container_width=True):
        st.markdown("### Duplicate submission alerts")
        st.caption("Private admin notifications · Sellers cannot see this panel.")
        if unreviewed_duplicates:
            for dup in unreviewed_duplicates:
                with st.container(border=True):
                    st.markdown(f"**{dup['email']}**")
                    st.caption(f"Received {dup['submit_date']} · Seller: {dup['seller_name']}")
                    st.write(f"Original: {dup['previous_submit_date']} · {dup['previous_seller_name']}")
                    st.write(f"Original status: {dup['latest_previous_status']} · Report: {('#' + str(dup['latest_previous_report_id'])) if dup.get('latest_previous_report_id') else 'Not dispatched'}")
                    st.caption(f"Original payout: PKR {float(dup['latest_previous_payout'] or 0):,.2f} · {dup['latest_previous_payout_status']}")
                    if st.button("Mark as reviewed", key=f"top_dup_review_{dup['id']}"):
                        db.mark_duplicate_event_reviewed(dup["id"])
                        st.rerun()
        else:
            st.success("No new duplicate notifications.")

if page == "Overview":
    st.markdown('<div class="hero"><h2>Operations overview</h2><p>Your control room for seller activity, account submissions and report dispatch.</p></div>',unsafe_allow_html=True)
    total = len(today_accounts)
    pending = sum(1 for a in today_accounts if a["status"] == "pending")
    good = sum(1 for a in today_accounts if a["status"] == "good")
    returned = sum(1 for a in today_accounts if a["status"] == "returned")
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Registered sellers",len(sellers))
    m2.metric("Total accounts",total)
    m3.metric("Awaiting review",pending)
    m4.metric("Returned accounts",returned)
    c1,c2 = st.columns([1.25,1])
    with c1:
        st.markdown('<div class="panel"><div class="eyebrow">LATEST SUBMISSIONS</div><h3>Account activity</h3>',unsafe_allow_html=True)
        if today_accounts:
            df = pd.DataFrame(today_accounts)[["submit_date","seller_name","email","status"]].head(8)
            st.dataframe(df,use_container_width=True,hide_index=True)
        else: st.info("Abhi koi seller accounts upload nahi kiye.")
        st.markdown("</div>",unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="panel"><div class="eyebrow">SELLER NETWORK</div><h3>Seller snapshot</h3>',unsafe_allow_html=True)
        if sellers:
            st.dataframe(pd.DataFrame(sellers)[["name","email","whatsapp","custom_rate"]],use_container_width=True,hide_index=True)
        else: st.info("Abhi koi seller registered nahi hai.")
        st.markdown("</div>",unsafe_allow_html=True)
    st.markdown("### Quick actions")
    a,b,c = st.columns(3)
    with a:
        if st.button("🚀 Start bulk dispatch",use_container_width=True):
            st.session_state["admin_nav_jump"]="Bulk Dispatch"; st.rerun()
    with b:
        if st.button("👥 Manage sellers",use_container_width=True):
            st.session_state["admin_nav_jump"]="Seller Management"; st.rerun()
    with c:
        if st.button("🗂️ Open database history",use_container_width=True):
            st.session_state["admin_nav_jump"]="Database History"; st.rerun()

elif page == "Bulk Dispatch":
    st.markdown('<div class="hero"><h2>Verification progress & bulk seller reports</h2><p>Save Good/Bad checks over multiple days. Unchecked accounts stay Pending and cannot be paid or dispatched as Good.</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="panel">',unsafe_allow_html=True)
    st.subheader("1 · Select submission date")
    if not dates:
        st.info("Abhi kisi seller ne accounts upload nahi kiye.")
    else:
        target_date = st.selectbox("Submission date to verify", dates, index=0)
        summary = db.get_date_verification_summary(target_date)
        st.markdown("### Verification status")
        v1,v2,v3,v4,v5 = st.columns(5)
        v1.metric("Submitted", summary["total_count"])
        v2.metric("Good", summary["good_count"])
        v3.metric("Bad", summary["bad_count"])
        v4.metric("Duplicates", summary["duplicate_count"])
        v5.metric("Still pending", summary["pending_count"])
        st.info("Aap aaj, kal ya parson jitne accounts check karein, unki Good aur Bad lists save karte rahein. Jo email abhi list mein nahi, woh Pending rahegi — automatically Good nahi hogi.")

        default_reason = st.selectbox("Default defect reason", ["Verify Required","Phone Number Required","Disabled / Banned","Wrong Password"])
        st.markdown("### 2 · Save verification progress")
        good_input = st.text_area("Good / Approved emails (one email per line)", height=130, key=f"good_accounts_{target_date}", placeholder="good1@example.com\ngood2@example.com")
        st.markdown("#### Bad accounts · OCR or paste")
        adm_ocr = st.file_uploader("Upload Bad Accounts Image", type=["png","jpg","jpeg","webp"], key=f"bad_ocr_{target_date}")
        bad_text = ""
        bad_widget_key = f"bad_accounts_{target_date}"
        if adm_ocr:
            with st.spinner("Image scan ho rahi hai..."):
                raw = ocr_extractor.extract_text_from_image(adm_ocr)
                ems = ocr_extractor.extract_emails_only(raw)
                if ems:
                    bad_text = "\n".join(ems)
                    fingerprint = f"{adm_ocr.name}:{adm_ocr.size}"
                    loaded_key = f"bad_ocr_loaded_{target_date}"
                    if st.session_state.get(loaded_key) != fingerprint:
                        st.session_state[bad_widget_key] = bad_text
                        st.session_state[loaded_key] = fingerprint
                    st.success(f"{len(ems)} bad emails screenshot se nikal aayi hain!")
        bad_input = st.text_area("Bad / Returned emails (email | reason)", height=150, key=bad_widget_key, placeholder="bad1@example.com | Disabled / Banned")
        if st.button("Save checked accounts only", type="primary"):
            good_emails = [email.lower() for email in EMAIL_RE.findall(good_input or "")]
            bad_map = parse_bad_emails_with_reasons(bad_input, default_reason)
            if not good_emails and not bad_map:
                st.warning("Pehle checked Good ya Bad emails enter karein.")
            else:
                saved = db.update_account_verification(target_date, good_emails, bad_map)
                st.success(f'Progress saved: {saved["good_updated"]} Good and {saved["bad_updated"]} Bad account records updated. {saved["unmatched_emails"]} entries did not match an editable account or were already locked. Unchecked accounts are still Pending.')
                st.rerun()

        st.markdown("### 3 · Finalize and dispatch all seller reports")
        current_summary = db.get_date_verification_summary(target_date)
        if current_summary["pending_count"]:
            st.warning(f'{current_summary["pending_count"]} accounts abhi Pending hain. Final reports aur payment calculations tab tak dispatch nahi hongi jab tak sab non-duplicate accounts verify na ho jayein.')
        if st.button("Send all seller reports for this date", type="primary", disabled=current_summary["pending_count"] > 0):
            ok, message, results = db.dispatch_verified_reports(target_date)
            if ok and results:
                st.success(message)
                st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
                st.markdown("### Seller WhatsApp report links")
                for item in results:
                    phone = db.normalize_whatsapp(item.get("whatsapp") or "")
                    if phone:
                        msg = f'Ahmad Earn Hub report for {target_date}: Total {item["total"]}, Good {item["good"]}, Bad {item["bad"]}, Payment PKR {item["payout"]:,.2f}. Please open your Seller Reports for full details.'
                        st.markdown(f'- **{item["seller"]}** · [Open WhatsApp report](https://wa.me/{phone}?text={quote(msg)})')
                    else:
                        st.caption(f'{item["seller"]}: WhatsApp number missing.')
            else:
                st.warning(message)
    st.markdown("</div>", unsafe_allow_html=True)

elif page == "Seller Management":
    st.markdown('<div class="hero"><h2>Seller management</h2><p>Review seller profiles, update custom rates and manage seller records.</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="panel">',unsafe_allow_html=True)
    st.subheader("Manage sellers, custom rates & delete seller")
    if sellers:
        s_map = {f'{s["name"]} ({s["tenant_id"]})':s for s in sellers}
        selected_label = st.selectbox("Select specific seller",list(s_map.keys()))
        sel = s_map[selected_label]
        c1,c2,c3 = st.columns(3)
        c1.metric("Custom rate (PKR)",sel["custom_rate"])
        c2.metric("Payout method",sel["payout_method"] or "Not set")
        c3.metric("Account / IBAN",sel["payout_account"] or "Not set")
        seller_phone = db.normalize_whatsapp(sel.get("whatsapp") or "")
        st.markdown(f'**WhatsApp:** {sel.get("whatsapp") or "Not provided"}' + (f' · [Contact seller](https://wa.me/{seller_phone})' if seller_phone else ""))
        with st.form(f'edit_seller_whatsapp_{sel["tenant_id"]}'):
            wa_edit = st.text_input("Seller WhatsApp (country code required)", value=sel.get("whatsapp") or "")
            save_wa = st.form_submit_button("Update WhatsApp number")
        if save_wa:
            ok, msg = db.update_seller_whatsapp(sel["tenant_id"], wa_edit)
            st.success(msg) if ok else st.error(msg)
            if ok:
                st.rerun()
        col_r,col_d = st.columns([1.5,1])
        with col_r:
            st.markdown("### Update seller rate")
            new_rate = st.number_input("Update rate (PKR)",min_value=0.0,value=float(sel["custom_rate"]),step=10.0)
            if st.button("Save seller rate",type="primary"):
                db.update_seller_rate(sel["tenant_id"],new_rate)
                st.success("Rate update ho gaya!")
                st.rerun()
        with col_d:
            st.markdown("### ⚠️ Delete seller")
            confirm_del = st.checkbox(f'Confirm delete {sel["name"]} & all data',key=f'chk_del_{sel["tenant_id"]}')
            if st.button("🗑️ Delete seller permanently",disabled=not confirm_del):
                db.delete_seller_completely(sel["tenant_id"])
                st.success(f'{sel["name"]} ka account aur sara data delete ho gaya!')
                st.rerun()
        st.markdown("### Daily seller performance")
        seller_dates = sorted({x["submit_date"] for x in db.get_accounts(tenant_id=sel["tenant_id"],include_archived=True,admin_view=True)}, reverse=True)
        if seller_dates:
            chosen_day = st.selectbox("Select submission date", seller_dates, key=f"seller_day_{sel['tenant_id']}")
            day_accounts = db.get_accounts(tenant_id=sel["tenant_id"], submit_date=chosen_day, include_archived=True, admin_view=True)
            archive_summary = next(
                (row for row in db.get_daily_archive(chosen_day) if row["tenant_id"] == sel["tenant_id"]),
                None
            )
            day_total = int(archive_summary["total_count"]) if archive_summary else len(day_accounts)
            day_good = int(archive_summary["good_count"]) if archive_summary else sum(1 for x in day_accounts if x["status"] == "good")
            day_returned = int(archive_summary["bad_count"]) if archive_summary else sum(1 for x in day_accounts if x["status"] == "returned")
            day_pending = int(archive_summary["pending_count"]) if archive_summary else sum(1 for x in day_accounts if x["status"] == "pending")
            day_duplicates = int(archive_summary["duplicate_count"]) if archive_summary else sum(1 for x in day_accounts if x["status"] == "duplicate")
            d1,d2,d3,d4,d5 = st.columns(5)
            d1.metric("Total", day_total)
            d2.metric("Good", day_good)
            d3.metric("Returned", day_returned)
            d4.metric("Pending", day_pending)
            d5.metric("Duplicates", day_duplicates)
            st.markdown("#### Bad / Duplicate accounts & reasons")
            returned_rows = db.get_bad_accounts_for_giving_report(chosen_day, sel["tenant_id"])
            if returned_rows:
                st.dataframe(pd.DataFrame(returned_rows)[["email","status","defect_reason"]], use_container_width=True, hide_index=True)
            else:
                st.success("Is date par koi bad ya duplicate account nahi.")
            st.markdown("### Seller accounts")
            s_accs = day_accounts
        else:
            st.info("Is seller ka abhi koi account record nahi.")
            s_accs = []
        if s_accs:
            df_s = pd.DataFrame(s_accs)[["submit_date","submit_day","email","status","defect_reason"]]
            st.dataframe(df_s,use_container_width=True,hide_index=True)
            emails_txt = "\n".join(df_s["email"].tolist())
            st.markdown("#### Single-click copy")
            st.code(emails_txt,language=None)
            dl1,dl2 = st.columns(2)
            with dl1:
                st.download_button("📄 Download emails (TXT)",data=emails_txt,file_name=f'{sel["name"].replace(" ","_")}_emails.txt',mime="text/plain")
            with dl2:
                st.download_button("📊 Download full report (CSV)",data=df_s.to_csv(index=False),file_name=f'{sel["name"].replace(" ","_")}_accounts.csv',mime="text/csv")
        else: st.caption("Is seller ne abhi tak koi accounts upload nahi kiye.")
    else: st.info("Abhi koi seller registered nahi hai.")
    st.markdown("</div>",unsafe_allow_html=True)

elif page == "Duplicate Mails":
    st.markdown('<div class="hero"><h2>Duplicate received mails</h2><p>Central admin-only record of duplicate email submissions across all sellers.</p></div>', unsafe_allow_html=True)
    duplicate_events = db.get_duplicate_events()
    if duplicate_events:
        duplicate_sellers = sorted({x.get("seller_name") or "Unknown seller" for x in duplicate_events})
        seller_filter_options = ["All sellers"] + duplicate_sellers
        selected_duplicate_seller = st.selectbox("Filter by seller", seller_filter_options, key="duplicate_module_seller_filter")
        filtered_duplicates = duplicate_events if selected_duplicate_seller == "All sellers" else [x for x in duplicate_events if (x.get("seller_name") or "Unknown seller") == selected_duplicate_seller]
        pending_duplicates = [x for x in filtered_duplicates if not x.get("reviewed_at")]
        total_col, pending_col, reviewed_col = st.columns(3)
        total_col.metric("Total duplicate records", len(filtered_duplicates))
        pending_col.metric("Awaiting review", len(pending_duplicates))
        reviewed_col.metric("Reviewed", len(filtered_duplicates) - len(pending_duplicates))
        duplicate_rows = []
        for dup in filtered_duplicates:
            duplicate_rows.append({
                "ID": dup["id"],
                "Duplicate Email": dup["email"],
                "Received Date": dup["submit_date"],
                "Received By": dup["seller_name"],
                "Original Date": dup["previous_submit_date"],
                "Original Seller": dup["previous_seller_name"],
                "Original Status": dup["latest_previous_status"],
                "Original Report": f'#{dup["latest_previous_report_id"]}' if dup.get("latest_previous_report_id") else "Not dispatched",
                "Original Good": dup["latest_previous_good_count"],
                "Original Bad": dup["latest_previous_bad_count"],
                "Original Payout (PKR)": float(dup["latest_previous_payout"] or 0),
                "Payout Status": dup["latest_previous_payout_status"],
                "Alert Reviewed": "Yes" if dup.get("reviewed_at") else "No",
            })
        st.dataframe(pd.DataFrame(duplicate_rows), use_container_width=True, hide_index=True)
        if pending_duplicates:
            st.markdown("### Review pending duplicate alerts")
            review_options = {f'{x["email"]} · {x["seller_name"]} · {x["submit_date"]} (#{x["id"]})': x["id"] for x in pending_duplicates}
            selected_review_label = st.selectbox("Select duplicate alert", list(review_options.keys()), key="duplicate_module_review_select")
            if st.button("Mark selected alert as reviewed", type="primary"):
                db.mark_duplicate_event_reviewed(review_options[selected_review_label])
                st.rerun()
            if st.button("Mark all filtered alerts as reviewed", key="duplicate_module_review_all"):
                for duplicate in pending_duplicates:
                    db.mark_duplicate_event_reviewed(duplicate["id"])
                st.rerun()
    else:
        st.success("Abhi koi duplicate received mail record nahi hai.")

elif page == "Payout Requests":
    st.markdown('<div class="hero"><h2>Seller payout requests</h2><p>Verify payout requests, then mark them paid only after payment has been completed.</p></div>', unsafe_allow_html=True)
    requests = db.get_payout_requests()
    if not requests:
        st.info("Abhi koi payout request nahi aayi.")
    else:
        for req in requests:
            status_label = req["status"].replace("_", " ").title()
            with st.expander(f'#{req["id"]} · {req["seller_name"]} · PKR {float(req["amount"]):,.2f} · {status_label}', expanded=req["status"] in ("pending","verified")):
                c1,c2,c3 = st.columns(3)
                c1.metric("Requested amount", f'PKR {float(req["amount"]):,.2f}')
                c2.metric("Status", status_label)
                c3.metric("Requested at", req["created_at"])
                st.write(f'**Payout method:** {req.get("payout_method") or "Not set"}')
                st.write(f'**Account / Wallet:** {req.get("payout_account") or "Not set"}')
                seller_record = next((x for x in sellers if x["tenant_id"] == req["tenant_id"]), {})
                req_phone = db.normalize_whatsapp(seller_record.get("whatsapp") or "")
                st.write(f'**Seller WhatsApp:** {seller_record.get("whatsapp") or "Not provided"}')
                if req_phone:
                    st.markdown(f'[Contact seller on WhatsApp](https://wa.me/{req_phone})')
                req_report_ids = set(req.get("report_ids") or [])
                req_reports = [r for r in db.get_reports(tenant_id=req["tenant_id"]) if r["id"] in req_report_ids]
                if req_reports:
                    st.markdown("#### Reports included in this payout request")
                    st.dataframe(pd.DataFrame(req_reports)[["report_date","total_count","good_count","bad_count","rate_applied","payout_amount","payout_status"]], use_container_width=True, hide_index=True)
                    for report in req_reports:
                        report_lists = db.get_report_account_lists(req["tenant_id"], report["report_date"])
                        with st.expander(f'Account verification details · {report["report_date"]}'):
                            st.markdown(f'**Good / Approved ({len(report_lists["good_emails"])}):**')
                            if report_lists["good_emails"]:
                                st.code("\n".join(report_lists["good_emails"]), language=None)
                            else:
                                st.caption("No Good accounts.")
                            st.markdown(f'**Bad / Returned ({len(report_lists["bad_lines"])}):**')
                            if report_lists["bad_lines"]:
                                st.code("\n".join(report_lists["bad_lines"]), language=None)
                            else:
                                st.caption("No returned accounts.")
                note = st.text_input("Admin note (optional)", value=req.get("admin_note") or "", key=f'payout_note_{req["id"]}')
                if req["status"] == "pending":
                    if st.button("Verify request", key=f'verify_payout_{req["id"]}', type="primary"):
                        ok, msg = db.update_payout_request(req["id"], "verify", note)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()
                elif req["status"] == "verified":
                    st.warning("Verified — payment abhi confirm nahi hui. Transfer complete hone ke baad hi Paid karein.")
                    if st.button("Mark as Paid", key=f'paid_payout_{req["id"]}', type="primary"):
                        ok, msg = db.update_payout_request(req["id"], "paid", note)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()
                else:
                    st.success(f'Paid on {req.get("paid_at") or "date unavailable"}')
elif page == "Database History":
    st.markdown('<div class="hero"><h2>Database history</h2><p>Filter account records by date, export data and review dispatched report history.</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="panel">',unsafe_allow_html=True)
    st.subheader("Complete database history")
    f_date = st.selectbox("Filter by date",["ALL"]+dates)
    st.markdown("### Permanent date-wise seller archive")
    archive_rows = db.get_daily_archive(f_date)
    if archive_rows:
        archive_df = pd.DataFrame(archive_rows)
        st.dataframe(archive_df[["submit_date","seller_name","total_count","good_count","bad_count","duplicate_count","pending_count","payout_amount","payout_status"]], use_container_width=True, hide_index=True)
        st.download_button("Download date-wise archive CSV", data=archive_df.to_csv(index=False), file_name=f"daily_archive_{f_date}.csv", mime="text/csv")
    else:
        st.info("Selected date ke liye archive records nahi mile.")
    all_accs = db.get_accounts(submit_date=f_date,include_archived=True,admin_view=True)
    if all_accs:
        df_all = pd.DataFrame(all_accs)[["submit_date","submit_day","seller_name","email","status","defect_reason"]]
        st.dataframe(df_all,use_container_width=True,hide_index=True)
        all_emails_txt = "\n".join(df_all["email"].tolist())
        st.markdown("#### Single-click copy all filtered emails")
        st.code(all_emails_txt,language=None)
        b1,b2,b3 = st.columns(3)
        with b1:
            st.download_button("📄 Download TXT",data=all_emails_txt,file_name=f"ahmad_earn_{f_date}.txt",mime="text/plain")
        with b2:
            st.download_button("📊 Download CSV",data=df_all.to_csv(index=False),file_name=f"ahmad_earn_{f_date}.csv",mime="text/csv")
        with b3:
            confirm_date_del = st.checkbox(f"Confirm delete records for {f_date}",key=f"del_dt_{f_date}")
            if st.button("🗑️ Delete filtered records",disabled=not confirm_date_del):
                db.delete_records_by_date(f_date)
                st.success(f"{f_date} ka record delete ho gaya!")
                st.rerun()
    else: st.info("Koi record nahi mila.")
    st.markdown("### Dispatched reports history")
    all_reps = db.get_reports(report_date=f_date)
    if all_reps:
        st.dataframe(pd.DataFrame(all_reps)[["report_date","report_day","seller_name","total_count","good_count","bad_count","payout_amount","status"]],use_container_width=True,hide_index=True)
    else: st.caption("Is date ke liye dispatched report available nahi.")
    st.markdown("</div>",unsafe_allow_html=True)

elif page == "Seller Chat":
    st.markdown('<div class="hero"><h2>Seller support chat</h2><p>Private conversations between an individual seller and the admin team.</p></div>', unsafe_allow_html=True)
    if not sellers:
        st.info("Abhi koi seller registered nahi hai.")
    else:
        seller_options = {f'{item["name"]} ({item["tenant_id"]})': item for item in sellers}
        selected_seller_label = st.selectbox("Select seller conversation", list(seller_options.keys()))
        chat_seller = seller_options[selected_seller_label]
        st.caption(f'Conversation with {chat_seller["name"]} · {chat_seller["email"]}')
        messages = db.get_seller_chat_messages(chat_seller["tenant_id"])
        if not messages:
            st.info("Is seller ki chat abhi empty hai.")
        for message in messages:
            is_admin = message["sender_role"] == "admin"
            with st.container(border=True):
                left, right = st.columns([4, 1])
                left.markdown(f'**{message["sender_name"]}** · {"Admin" if is_admin else "Seller"}')
                right.caption(message["created_at"])
                st.write(message["message"])
        with st.form(f'admin_chat_form_{chat_seller["tenant_id"]}', clear_on_submit=True):
            reply = st.text_area("Reply to seller", height=100)
            send_reply = st.form_submit_button("Send reply", type="primary")
        if send_reply:
            ok, msg = db.send_seller_chat_message(
                chat_seller["tenant_id"], st.session_state.admin_user["tenant_id"], "admin", reply
            )
            st.success(msg) if ok else st.warning(msg)
            if ok:
                st.rerun()

elif page == "Admin Reports":
    st.markdown('<div class="hero"><h2>Private admin reports & Giving Report</h2><p>Share internal information and bad-account-only reports with another administrator. Sellers cannot access this area.</p></div>', unsafe_allow_html=True)
    admins = db.get_admins()
    st.markdown("### Giving Report · Bad accounts only")
    giving_dates = db.get_available_dates()
    if giving_dates:
        giving_date = st.selectbox("Submission date for Giving Report", giving_dates, key="giving_report_date")
        giving_seller_options = {"All sellers": None}
        giving_seller_options.update({f'{x["name"]} ({x["tenant_id"]})': x["tenant_id"] for x in sellers})
        giving_seller_label = st.selectbox("Seller filter", list(giving_seller_options.keys()), key="giving_report_seller")
        bad_rows = db.get_bad_accounts_for_giving_report(giving_date, giving_seller_options[giving_seller_label])
        if bad_rows:
            bad_text = "\n".join(f'{x["email"]} | {x["seller_name"]} | {x["status"]} | {x["defect_reason"] or "Duplicate / excluded"}' for x in bad_rows)
            st.caption(f'{len(bad_rows)} bad/duplicate accounts selected. Good accounts are not included.')
            st.code(bad_text, language=None)
            st.download_button("Download Giving Report (TXT)", data=bad_text, file_name=f"giving_report_{giving_date}.txt", mime="text/plain")
            giving_admins = db.get_admins()
            giving_recipients = [x for x in giving_admins if x["tenant_id"] != st.session_state.admin_user["tenant_id"]]
            if giving_recipients:
                giving_admin_map = {f'{x["name"]} ({x["email"]})': x for x in giving_recipients}
                with st.form("giving_report_form"):
                    giving_recipient_label = st.selectbox("Send Giving Report to admin", list(giving_admin_map.keys()))
                    friend_whatsapp = st.text_input("Friend's WhatsApp number (optional, country code)")
                    giving_message = st.text_area("Message", value=f"Bad accounts report for {giving_date}. Total bad/duplicate: {len(bad_rows)}.")
                    send_giving = st.form_submit_button("Send Giving Report")
                if send_giving:
                    recipient = giving_admin_map[giving_recipient_label]
                    payload = bad_text.encode("utf-8")
                    ok, msg = db.send_admin_report(st.session_state.admin_user["tenant_id"], recipient["tenant_id"], f"Giving Report - {giving_date}", giving_message, f"giving_report_{giving_date}.txt", payload)
                    st.success(msg) if ok else st.error(msg)
                    wa_digits = db.normalize_whatsapp(friend_whatsapp)
                    if ok and wa_digits:
                        wa_message = (
                            f"Ahmad Earn Hub — Giving Report for {giving_date}\n"
                            f"Bad/duplicate accounts: {len(bad_rows)}\n\n"
                            + (bad_text if len(bad_text) <= 5000 else "The complete list is attached in the Admin Reports inbox. Please download it there.")
                        )
                        st.markdown(f'[Share Giving Report on WhatsApp](https://wa.me/{wa_digits}?text={quote(wa_message)})')
            else:
                st.info("Giving Report bhejne ke liye pehle doosra admin account create karein.")
        else:
            st.success("Is date/filter ke liye koi bad account nahi. Giving Report empty hai.")
    else:
        st.info("Abhi koi submission date available nahi.")
    st.markdown("### Admin accounts")
    with st.expander("Create another admin login"):
        with st.form("create_admin_account_form"):
            admin_name = st.text_input("Admin name")
            admin_email = st.text_input("Admin email")
            admin_password = st.text_input("Temporary password (minimum 8 characters)", type="password")
            create_admin_submit = st.form_submit_button("Create admin account")
        if create_admin_submit:
            ok, msg = db.create_admin_account(admin_name, admin_email, admin_password)
            st.success(msg) if ok else st.error(msg)
            if ok:
                st.rerun()

    admins = db.get_admins()
    other_admins = [item for item in admins if item["tenant_id"] != st.session_state.admin_user["tenant_id"]]
    st.markdown("### Send an internal report")
    if not other_admins:
        st.info("Pehle doosra admin account create karein. Uske baad aap usko report send kar sakenge.")
    else:
        admin_map = {f'{item["name"]} ({item["email"]})': item for item in other_admins}
        with st.form("send_admin_report_form"):
            recipient_label = st.selectbox("Send to admin", list(admin_map.keys()))
            report_title = st.text_input("Report title", placeholder="Daily performance report")
            report_message = st.text_area("Message / report details", height=130)
            report_file = st.file_uploader(
                "Attach report file (optional)",
                type=["pdf", "csv", "xlsx", "txt", "png", "jpg", "jpeg"]
            )
            send_report_submit = st.form_submit_button("Send report")
        if send_report_submit:
            file_bytes = report_file.getvalue() if report_file else None
            file_name = report_file.name if report_file else ""
            if file_bytes and len(file_bytes) > 10 * 1024 * 1024:
                st.error("Attachment 10 MB se chhoti honi chahiye.")
            else:
                recipient = admin_map[recipient_label]
                ok, msg = db.send_admin_report(
                    st.session_state.admin_user["tenant_id"],
                    recipient["tenant_id"],
                    report_title,
                    report_message,
                    file_name,
                    file_bytes
                )
                st.success(msg) if ok else st.error(msg)
                if ok:
                    st.rerun()

    st.markdown("### Inbox & sent reports")
    shared_reports = db.get_admin_reports(st.session_state.admin_user["tenant_id"])
    unread_reports = sum(1 for x in shared_reports if x["recipient_tenant_id"] == st.session_state.admin_user["tenant_id"] and not x.get("read_at"))
    st.metric("Unread internal reports", unread_reports)
    if not shared_reports:
        st.info("Abhi koi internal report receive ya send nahi hui.")
    for report in shared_reports:
        received = report["recipient_tenant_id"] == st.session_state.admin_user["tenant_id"]
        direction = "Received from" if received else "Sent to"
        other_name = report["sender_name"] if received else report["recipient_name"]
        with st.expander(f'#{report["id"]} · {report["title"]} · {direction} {other_name} · {report["created_at"]}'):
            st.write(report.get("message") or "No message")
            if received and not report.get("read_at"):
                if st.button("Mark as read", key=f'admin_report_read_{report["id"]}'):
                    db.mark_admin_report_read(report["id"], st.session_state.admin_user["tenant_id"])
                    st.rerun()
            elif received:
                st.caption(f'Read · {report["read_at"]}')
            if report.get("attachment_name") and report.get("attachment_data") is not None:
                attachment = bytes(report["attachment_data"])
                st.download_button(
                    f'Download {report["attachment_name"]}',
                    data=attachment,
                    file_name=report["attachment_name"],
                    key=f'admin_report_download_{report["id"]}'
                )

