import streamlit as st
import pandas as pd
from datetime import datetime
import db
import ocr_extractor

st.set_page_config(page_title="Seller Portal | Ahmad Earn Hub", page_icon="📦", layout="wide")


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
