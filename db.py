import os
import hashlib
import secrets
from datetime import datetime
from typing import List, Dict, Optional, Tuple

import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st


def get_db_url() -> str:
    try:
        if "DATABASE_URL" in st.secrets:
            return st.secrets["DATABASE_URL"]
    except Exception:
        pass
    return os.getenv("DATABASE_URL", "")


def get_conn():
    url = get_db_url()
    if not url:
        raise RuntimeError(
            "DATABASE_URL missing! Streamlit Cloud Secrets mein DATABASE_URL lagayein."
        )
    if "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"
    return psycopg2.connect(url, cursor_factory=RealDictCursor)


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
        return hash_password(password, salt) == stored
    except Exception:
        return False


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            tenant_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'seller',
            custom_rate DOUBLE PRECISION NOT NULL DEFAULT 100.0,
            payout_method TEXT DEFAULT '',
            payout_account TEXT DEFAULT '',
            whatsapp TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id SERIAL PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            batch_id TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT DEFAULT '',
            submit_date TEXT NOT NULL,
            submit_day TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            defect_reason TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            UNIQUE(tenant_id, email, submit_date)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id SERIAL PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            report_date TEXT NOT NULL,
            report_day TEXT NOT NULL,
            total_count INTEGER NOT NULL,
            good_count INTEGER NOT NULL,
            bad_count INTEGER NOT NULL,
            rate_applied DOUBLE PRECISION NOT NULL,
            payout_amount DOUBLE PRECISION NOT NULL,
            status TEXT NOT NULL,
            message TEXT NOT NULL,
            bad_emails_json TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            token TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS payout_status TEXT NOT NULL DEFAULT 'unpaid'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS payout_requests (
            id SERIAL PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            amount DOUBLE PRECISION NOT NULL,
            report_ids INTEGER[] NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL,
            verified_at TEXT DEFAULT '',
            paid_at TEXT DEFAULT '',
            admin_note TEXT DEFAULT ''
        )
    """)

    # Seller/admin conversation records, isolated per seller tenant.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS seller_chat_messages (
            id BIGSERIAL PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            sender_tenant_id TEXT NOT NULL,
            sender_role TEXT NOT NULL CHECK (sender_role IN ('seller', 'admin')),
            sender_name TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_seller_chat_tenant_id ON seller_chat_messages (tenant_id, id)")

    # Private admin-to-admin report sharing. Optional attachments live in PostgreSQL.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admin_reports (
            id BIGSERIAL PRIMARY KEY,
            sender_tenant_id TEXT NOT NULL,
            recipient_tenant_id TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT DEFAULT '',
            attachment_name TEXT DEFAULT '',
            attachment_data BYTEA,
            created_at TEXT NOT NULL,
            read_at TEXT DEFAULT ''
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_admin_reports_recipient ON admin_reports (recipient_tenant_id, id DESC)")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Seed Admin
    cur.execute("SELECT id FROM users WHERE email = %s", ("admin@sellerhub.pro",))
    if not cur.fetchone():
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, created_at)
            VALUES (%s, %s, %s, %s, 'admin', 0.0, %s)
        """, ("TENANT-ADMIN", "Master Admin", "admin@sellerhub.pro", hash_password("admin123"), now))

    # Seed Demo Seller
    cur.execute("SELECT id FROM users WHERE email = %s", ("ali@sellerhub.pro",))
    if not cur.fetchone():
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, payout_method, payout_account, whatsapp, created_at)
            VALUES (%s, %s, %s, %s, 'seller', 120.0, 'JazzCash', '0300-1234567', '923001234567', %s)
        """, ("TENANT-SLR-1001", "Ali Raza", "ali@sellerhub.pro", hash_password("seller123"), now))

    conn.commit()
    cur.close()
    conn.close()


# ---------- PERSISTENT LOGIN SESSIONS ----------
def create_session_token(tenant_id: str) -> str:
    token = secrets.token_urlsafe(24)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO user_sessions (token, tenant_id, created_at) VALUES (%s, %s, %s)",
        (token, tenant_id, now)
    )
    conn.commit()
    cur.close()
    conn.close()
    return token


def get_user_by_token(token: str, required_role: Optional[str] = None) -> Optional[Dict]:
    if not token:
        return None
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.* FROM user_sessions s
        JOIN users u ON s.tenant_id = u.tenant_id
        WHERE s.token = %s
    """, (token,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    if required_role and row["role"] != required_role:
        return None
    return dict(row)


def delete_session_token(token: str):
    if not token:
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_sessions WHERE token = %s", (token,))
    conn.commit()
    cur.close()
    conn.close()


# ---------- USERS & AUTH ----------
def register_seller(name: str, email: str, password: str, whatsapp: str = "") -> Tuple[bool, str]:
    conn = get_conn()
    cur = conn.cursor()
    try:
        email = email.strip().lower()
        if email == "admin@sellerhub.pro":
            return False, "Ye email reserved hai."
        tenant_id = f"TENANT-SLR-{secrets.randbelow(9000) + 1000}"
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, whatsapp, created_at)
            VALUES (%s, %s, %s, %s, 'seller', 100.0, %s, %s)
        """, (tenant_id, name.strip(), email, hash_password(password), whatsapp.strip(), now))
        conn.commit()
        st.cache_data.clear()
        return True, "Account ban gaya! Ab login karein."
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Ye email pehle se registered hai."
    finally:
        cur.close()
        conn.close()


def authenticate(email: str, password: str, required_role: Optional[str] = None) -> Optional[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    if required_role and row["role"] != required_role:
        return None
    return dict(row)


def update_payout_profile(tenant_id: str, method: str, account: str, whatsapp: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE users SET payout_method = %s, payout_account = %s, whatsapp = %s
        WHERE tenant_id = %s
    """, (method.strip(), account.strip(), whatsapp.strip(), tenant_id))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()


def update_seller_rate(tenant_id: str, rate: float):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET custom_rate = %s WHERE tenant_id = %s", (float(rate), tenant_id))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()


@st.cache_data(ttl=15, show_spinner=False)
def get_all_sellers() -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE role = 'seller' ORDER BY name ASC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(r) for r in rows]


def delete_seller_completely(tenant_id: str):
    if tenant_id == "TENANT-ADMIN":
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_sessions WHERE tenant_id = %s", (tenant_id,))
    cur.execute("DELETE FROM payout_requests WHERE tenant_id = %s", (tenant_id,))
    cur.execute("DELETE FROM accounts WHERE tenant_id = %s", (tenant_id,))
    cur.execute("DELETE FROM reports WHERE tenant_id = %s", (tenant_id,))
    cur.execute("DELETE FROM users WHERE tenant_id = %s AND role = 'seller'", (tenant_id,))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()


def delete_records_by_date(target_date: str):
    conn = get_conn()
    cur = conn.cursor()
    if target_date == "ALL":
        cur.execute("DELETE FROM accounts")
        cur.execute("DELETE FROM reports")
    else:
        cur.execute("DELETE FROM accounts WHERE submit_date = %s", (target_date,))
        cur.execute("DELETE FROM reports WHERE report_date = %s", (target_date,))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()


# ---------- ACCOUNTS & REPORTS ----------
def add_accounts(tenant_id: str, parsed_lines: List[Tuple[str, str]], submit_date: Optional[str] = None) -> Tuple[int, int]:
    now_dt = datetime.now()
    s_date = submit_date or now_dt.strftime("%Y-%m-%d")
    s_day = datetime.strptime(s_date, "%Y-%m-%d").strftime("%A")
    batch_id = f"B-{s_date.replace('-', '')}-{secrets.token_hex(2).upper()}"
    created_at = now_dt.strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    cur = conn.cursor()
    added = 0
    skipped = 0
    for em, pw in parsed_lines:
        em_clean = em.strip().lower()
        if not em_clean or "@" not in em_clean:
            continue
        cur.execute("""
            INSERT INTO accounts (tenant_id, batch_id, email, password, submit_date, submit_day, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending', %s)
            ON CONFLICT (tenant_id, email, submit_date) DO NOTHING
        """, (tenant_id, batch_id, em_clean, pw.strip(), s_date, s_day, created_at))
        if cur.rowcount == 1:
            added += 1
        else:
            skipped += 1
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()
    return added, skipped


@st.cache_data(ttl=15, show_spinner=False)
def get_available_dates() -> List[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT submit_date FROM accounts ORDER BY submit_date DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [r["submit_date"] for r in rows]


@st.cache_data(ttl=15, show_spinner=False)
def get_accounts(tenant_id: Optional[str] = None, submit_date: Optional[str] = None, include_archived: bool = True) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    q = """
        SELECT a.*, u.name as seller_name, u.custom_rate, u.whatsapp
        FROM accounts a
        JOIN users u ON a.tenant_id = u.tenant_id
        WHERE 1=1
    """
    params = []
    if tenant_id:
        q += " AND a.tenant_id = %s"
        params.append(tenant_id)
    if submit_date and submit_date != "ALL":
        q += " AND a.submit_date = %s"
        params.append(submit_date)
    if not include_archived:
        q += " AND a.status != 'archived'"
    q += " ORDER BY a.submit_date DESC, a.id DESC"
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(r) for r in rows]


def dispatch_bulk_report(bad_email_reasons: Dict[str, str], default_reason: str, target_date: str) -> List[Dict]:
    bad_map = {k.strip().lower(): (v.strip() if v and v.strip() else default_reason) for k, v in bad_email_reasons.items() if k.strip()}
    day_name = datetime.strptime(target_date, "%Y-%m-%d").strftime("%A")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT a.tenant_id, u.name, u.custom_rate, u.whatsapp
        FROM accounts a
        JOIN users u ON a.tenant_id = u.tenant_id
        WHERE a.submit_date = %s AND a.status != 'archived'
    """, (target_date,))
    sellers_in_date = cur.fetchall()

    results = []
    for s in sellers_in_date:
        tid = s["tenant_id"]
        rate = float(s["custom_rate"])
        cur.execute("""
            SELECT id, email FROM accounts
            WHERE tenant_id = %s AND submit_date = %s AND status != 'archived'
        """, (tid, target_date))
        accs = cur.fetchall()

        matched_bad_lines = []
        good_ids = []
        bad_updates = []
        for a in accs:
            em_low = a["email"].lower()
            if em_low in bad_map:
                em_reason = bad_map[em_low]
                matched_bad_lines.append(f"{a['email']} — {em_reason}")
                bad_updates.append((em_reason, a["id"]))
            else:
                good_ids.append(a["id"])

        if bad_updates:
            cur.executemany(
                "UPDATE accounts SET status = 'returned', defect_reason = %s WHERE id = %s",
                bad_updates
            )
        if good_ids:
            cur.executemany(
                "UPDATE accounts SET status = 'good', defect_reason = '' WHERE id = %s",
                [(aid,) for aid in good_ids]
            )

        total_c = len(accs)
        bad_c = len(matched_bad_lines)
        good_c = total_c - bad_c
        payout = round(good_c * rate, 2)
        status = "has_defects" if bad_c > 0 else "all_good"

        if bad_c == 0:
            msg = f"All Good! ({target_date} - {day_name}) aapke tamam {total_c} accounts clear hain. Admin se report/payment le lein."
        else:
            msg = f"Report ({target_date} - {day_name}): Total {total_c} | Good: {good_c} | Returned/Bad: {bad_c}."

        cur.execute("""
            INSERT INTO reports (tenant_id, report_date, report_day, total_count, good_count, bad_count, rate_applied, payout_amount, status, message, bad_emails_json, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (tid, target_date, day_name, total_c, good_c, bad_c, rate, payout, status, msg, "\n".join(matched_bad_lines), now))

        results.append({
            "seller": s["name"],
            "tenant_id": tid,
            "total": total_c,
            "good": good_c,
            "bad": bad_c,
            "payout": payout,
            "status": status,
            "whatsapp": s["whatsapp"],
            "message": msg
        })

    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()
    return results


@st.cache_data(ttl=15, show_spinner=False)
def get_reports(tenant_id: Optional[str] = None, report_date: Optional[str] = None) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    q = """
        SELECT r.*, u.name as seller_name, u.whatsapp
        FROM reports r
        JOIN users u ON r.tenant_id = u.tenant_id
        WHERE 1=1
    """
    params = []
    if tenant_id:
        q += " AND r.tenant_id = %s"
        params.append(tenant_id)
    if report_date and report_date != "ALL":
        q += " AND r.report_date = %s"
        params.append(report_date)
    q += " ORDER BY r.id DESC"
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(r) for r in rows]



@st.cache_data(ttl=15, show_spinner=False)
def get_payout_requests(tenant_id: Optional[str] = None) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    q = """
        SELECT p.*, u.name AS seller_name, u.email AS seller_email,
               u.payout_method, u.payout_account
        FROM payout_requests p
        JOIN users u ON p.tenant_id = u.tenant_id
        WHERE 1=1
    """
    params = []
    if tenant_id:
        q += " AND p.tenant_id = %s"
        params.append(tenant_id)
    q += " ORDER BY p.id DESC"
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(r) for r in rows]


def get_payout_summary(tenant_id: str) -> Dict:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT COALESCE(SUM(payout_amount), 0) AS available_amount,
               COUNT(*) AS report_count
        FROM reports
        WHERE tenant_id = %s AND payout_status = 'unpaid'
    """, (tenant_id,))
    row = cur.fetchone() or {}
    cur.execute("""
        SELECT COALESCE(SUM(payout_amount), 0) AS requested_amount
        FROM reports WHERE tenant_id = %s AND payout_status = 'requested'
    """, (tenant_id,))
    requested = cur.fetchone() or {}
    cur.execute("""
        SELECT COALESCE(SUM(payout_amount), 0) AS paid_amount
        FROM reports WHERE tenant_id = %s AND payout_status = 'paid'
    """, (tenant_id,))
    paid = cur.fetchone() or {}
    cur.close()
    conn.close()
    return {
        "available_amount": float(row.get("available_amount") or 0),
        "available_reports": int(row.get("report_count") or 0),
        "requested_amount": float(requested.get("requested_amount") or 0),
        "paid_amount": float(paid.get("paid_amount") or 0),
    }


def create_payout_request(tenant_id: str) -> Tuple[bool, str]:
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT id, payout_amount FROM reports
            WHERE tenant_id = %s AND payout_status = 'unpaid'
            ORDER BY report_date, id FOR UPDATE
        """, (tenant_id,))
        rows = cur.fetchall()
        if not rows:
            conn.rollback()
            return False, "Abhi koi unpaid balance available nahi hai."
        report_ids = [int(r["id"]) for r in rows]
        amount = round(sum(float(r["payout_amount"]) for r in rows), 2)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO payout_requests (tenant_id, amount, report_ids, status, created_at)
            VALUES (%s, %s, %s, 'pending', %s) RETURNING id
        """, (tenant_id, amount, report_ids, now))
        request_id = cur.fetchone()["id"]
        cur.execute("""
            UPDATE reports SET payout_status = 'requested'
            WHERE tenant_id = %s AND id = ANY(%s)
        """, (tenant_id, report_ids))
        conn.commit()
        st.cache_data.clear()
        return True, f"Payout request #{request_id} submit ho gayi. Amount: PKR {amount:,.2f}. TAT: 24 hours."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def update_payout_request(request_id: int, action: str, admin_note: str = "") -> Tuple[bool, str]:
    if action not in ("verify", "paid"):
        return False, "Invalid payout action."
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM payout_requests WHERE id = %s FOR UPDATE", (request_id,))
        req = cur.fetchone()
        if not req:
            conn.rollback()
            return False, "Payout request nahi mili."
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if action == "verify":
            if req["status"] != "pending":
                conn.rollback()
                return False, "Sirf pending request verify ho sakti hai."
            cur.execute("""
                UPDATE payout_requests SET status = 'verified', verified_at = %s, admin_note = %s
                WHERE id = %s
            """, (now, admin_note.strip(), request_id))
            message = "Request verified. Payment ke baad Mark Paid karein."
        else:
            if req["status"] != "verified":
                conn.rollback()
                return False, "Paid mark karne se pehle request verify karein."
            cur.execute("""
                UPDATE payout_requests SET status = 'paid', paid_at = %s, admin_note = %s
                WHERE id = %s
            """, (now, admin_note.strip(), request_id))
            cur.execute("""
                UPDATE reports SET payout_status = 'paid'
                WHERE tenant_id = %s AND id = ANY(%s)
            """, (req["tenant_id"], req["report_ids"]))
            message = "Payment marked as paid."
        conn.commit()
        st.cache_data.clear()
        return True, message
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def archive_seller_day(tenant_id: str, target_date: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE accounts SET status = 'archived'
        WHERE tenant_id = %s AND submit_date = %s
    """, (tenant_id, target_date))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()
