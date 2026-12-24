import os
import hashlib
import secrets
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import List, Dict, Optional, Tuple

import psycopg2
from psycopg2.extras import RealDictCursor
PKT = ZoneInfo("Asia/Karachi")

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


def _ensure_order_dispatch_schema(cur) -> None:
    """Idempotently ensure order-dispatch tables exist on the active DATABASE_URL."""
    cur.execute("""
        CREATE TABLE IF NOT EXISTS order_dispatch_batches (
            id BIGSERIAL PRIMARY KEY,
            order_number TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            reset_at TEXT DEFAULT ''
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_order_dispatch_batches_active ON order_dispatch_batches (order_number, status, id DESC)")
    cur.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS dispatch_batch_id BIGINT")
    cur.execute("ALTER TABLE seller_broadcast_reports ADD COLUMN IF NOT EXISTS dispatch_batch_id BIGINT")


def normalize_whatsapp(value: str) -> str:
    """Normalize WhatsApp numbers for wa.me links; convert Pakistani 03xx numbers to 92xx."""
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("0"):
        digits = "92" + digits[1:]
    elif len(digits) == 10 and digits.startswith("3"):
        digits = "92" + digits
    return digits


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
        CREATE TABLE IF NOT EXISTS seller_broadcast_reports (
            id BIGSERIAL PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            report_date TEXT NOT NULL,
            report_day TEXT NOT NULL,
            status_filter TEXT NOT NULL,
            title TEXT NOT NULL,
            account_lines TEXT NOT NULL DEFAULT '',
            account_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_seller_broadcast_reports_tenant ON seller_broadcast_reports (tenant_id, report_date, id DESC)")

    cur.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS dispatch_batch_id BIGINT")
    cur.execute("ALTER TABLE seller_broadcast_reports ADD COLUMN IF NOT EXISTS dispatch_batch_id BIGINT")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS order_dispatch_batches (
            id BIGSERIAL PRIMARY KEY,
            order_number TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            reset_at TEXT DEFAULT ''
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_order_dispatch_batches_active ON order_dispatch_batches (order_number, status, id DESC)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            token TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("ALTER TABLE accounts ADD COLUMN IF NOT EXISTS order_number TEXT NOT NULL DEFAULT '1'")
    cur.execute("ALTER TABLE reports ADD COLUMN IF NOT EXISTS order_number TEXT NOT NULL DEFAULT '1'")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS order_number_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            active_order_number TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        INSERT INTO order_number_settings (id, active_order_number, updated_at)
        VALUES (1, '1', %s) ON CONFLICT (id) DO NOTHING
    """, (datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S"),))
    cur.execute("CREATE INDEX IF NOT EXISTS idx_accounts_order_number ON accounts (order_number, submit_date, tenant_id)")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_schema_migrations (
            migration_key TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
    """)
    cur.execute("SELECT 1 FROM app_schema_migrations WHERE migration_key = 'legacy_order_numbers_v1'")
    if not cur.fetchone():
        cur.execute("UPDATE accounts SET order_number = 'LEGACY-' || submit_date WHERE order_number = '1'")
        cur.execute("UPDATE reports SET order_number = 'LEGACY-' || report_date WHERE order_number = '1'")
        cur.execute("INSERT INTO app_schema_migrations (migration_key, applied_at) VALUES ('legacy_order_numbers_v1', %s)",
                    (datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S"),))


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

    # Cross-date duplicate detection is private to administrators.
    cur.execute("ALTER TABLE accounts ADD COLUMN IF NOT EXISTS duplicate_of_account_id INTEGER")
    cur.execute("ALTER TABLE accounts ADD COLUMN IF NOT EXISTS archived_at TEXT DEFAULT ''")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS duplicate_events (
            id BIGSERIAL PRIMARY KEY,
            account_id INTEGER NOT NULL,
            tenant_id TEXT NOT NULL,
            email TEXT NOT NULL,
            submit_date TEXT NOT NULL,
            previous_account_id INTEGER NOT NULL,
            previous_tenant_id TEXT NOT NULL,
            previous_submit_date TEXT NOT NULL,
            previous_status TEXT NOT NULL,
            previous_report_id INTEGER,
            previous_good_count INTEGER NOT NULL DEFAULT 0,
            previous_bad_count INTEGER NOT NULL DEFAULT 0,
            previous_payout DOUBLE PRECISION NOT NULL DEFAULT 0,
            previous_payout_status TEXT DEFAULT 'unpaid',
            created_at TEXT NOT NULL,
            reviewed_at TEXT DEFAULT ''
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_duplicate_events_tenant_date ON duplicate_events (tenant_id, submit_date, id DESC)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_duplicate_events_reviewed ON duplicate_events (reviewed_at, id DESC)")

    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")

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
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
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
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    clean_whatsapp = normalize_whatsapp(whatsapp)
    if not clean_name or not clean_email or not password:
        return False, "Name, email aur password required hain."
    if len(password) < 8:
        return False, "Password kam az kam 8 characters ka hona chahiye."
    if len(clean_whatsapp) < 10 or len(clean_whatsapp) > 15:
        return False, "Valid WhatsApp number lazmi hai (country code ke sath, 10–15 digits)."
    if clean_email == "admin@sellerhub.pro":
        return False, "Ye email reserved hai."
    conn = get_conn()
    cur = conn.cursor()
    try:
        email = clean_email
        tenant_id = "TENANT-SLR-" + secrets.token_hex(6).upper()
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, whatsapp, created_at)
            VALUES (%s, %s, %s, %s, 'seller', 100.0, %s, %s)
        """, (tenant_id, clean_name, email, hash_password(password), clean_whatsapp, now))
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


def update_payout_profile(tenant_id: str, method: str, account: str, whatsapp: str) -> Tuple[bool, str]:
    clean_whatsapp = normalize_whatsapp(whatsapp)
    if len(clean_whatsapp) < 10 or len(clean_whatsapp) > 15:
        return False, "Valid WhatsApp number lazmi hai (country code ke sath)."
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE users SET payout_method = %s, payout_account = %s, whatsapp = %s
            WHERE tenant_id = %s AND role = 'seller'
        """, (method.strip(), account.strip(), clean_whatsapp, tenant_id))
        conn.commit()
        st.cache_data.clear()
        return True, "Payout profile update ho gaya."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def update_seller_rate(tenant_id: str, rate: float):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET custom_rate = %s WHERE tenant_id = %s AND role = 'seller'", (float(rate), tenant_id))
    conn.commit()
    cur.close()
    conn.close()
    st.cache_data.clear()


def update_seller_whatsapp(tenant_id: str, whatsapp: str) -> Tuple[bool, str]:
    clean_whatsapp = normalize_whatsapp(whatsapp)
    if len(clean_whatsapp) < 10 or len(clean_whatsapp) > 15:
        return False, "Valid WhatsApp number country code ke sath required hai."
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE users SET whatsapp = %s WHERE tenant_id = %s AND role = 'seller'", (clean_whatsapp, tenant_id))
        if cur.rowcount != 1:
            conn.rollback()
            return False, "Seller record nahi mila."
        conn.commit()
        st.cache_data.clear()
        return True, "Seller WhatsApp number update ho gaya."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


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
    """Save every new submission; repeat emails are retained but privately flagged for admins."""
    now_dt = datetime.now(PKT)
    s_date = submit_date or now_dt.strftime("%Y-%m-%d")
    s_day = datetime.strptime(s_date, "%Y-%m-%d").strftime("%A")
    batch_id = f"B-{s_date.replace('-', '')}-{secrets.token_hex(2).upper()}"
    created_at = now_dt.strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    cur = conn.cursor()
    added = 0
    skipped = 0
    try:
        # Self-heal the Order Number settings table before reading it. This protects
        # seller submissions if an older deployment/database missed the init_db migration.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS order_number_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                active_order_number TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        cur.execute("""
            INSERT INTO order_number_settings (id, active_order_number, updated_at)
            VALUES (1, '1', %s)
            ON CONFLICT (id) DO NOTHING
        """, (created_at,))

        # Coordinate submissions with verification and final dispatch for this date.
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (s_date,))
        cur.execute("SELECT active_order_number FROM order_number_settings WHERE id = 1 FOR SHARE")
        active_order = cur.fetchone()["active_order_number"]
        for em, pw in parsed_lines:
            em_clean = em.strip().lower()
            if not em_clean or "@" not in em_clean:
                continue
            # Serialize the same email across every seller/date to prevent concurrent double-payment.
            cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (em_clean,))
            # Same seller + same date: keep one account row, but create a private admin alert.
            cur.execute("""
                SELECT a.id, a.tenant_id, a.submit_date, a.status,
                       original.id AS original_id,
                       original.tenant_id AS original_tenant_id,
                       original.submit_date AS original_submit_date,
                       original.status AS original_status
                FROM accounts a
                JOIN accounts original
                  ON original.id = COALESCE(a.duplicate_of_account_id, a.id)
                WHERE a.tenant_id = %s AND a.email = %s AND a.submit_date = %s
                LIMIT 1
            """, (tenant_id, em_clean, s_date))
            same_day_existing = cur.fetchone()
            if same_day_existing:
                cur.execute("""
                    SELECT id, good_count, bad_count, payout_amount, payout_status
                    FROM reports WHERE tenant_id = %s AND report_date = %s
                    ORDER BY id DESC LIMIT 1
                """, (same_day_existing["original_tenant_id"], same_day_existing["original_submit_date"]))
                same_day_report = cur.fetchone() or {}
                cur.execute("""
                    INSERT INTO duplicate_events (
                        account_id, tenant_id, email, submit_date, previous_account_id,
                        previous_tenant_id, previous_submit_date, previous_status,
                        previous_report_id, previous_good_count, previous_bad_count,
                        previous_payout, previous_payout_status, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    same_day_existing["id"], tenant_id, em_clean, s_date,
                    same_day_existing["original_id"], same_day_existing["original_tenant_id"],
                    same_day_existing["original_submit_date"], same_day_existing["original_status"],
                    same_day_report.get("id"), same_day_report.get("good_count", 0),
                    same_day_report.get("bad_count", 0), same_day_report.get("payout_amount", 0),
                    same_day_report.get("payout_status", "unpaid"), created_at
                ))
                skipped += 1
                continue

            # Search the complete history across all sellers and dates before inserting.
            cur.execute("""
                SELECT original.id, original.tenant_id, original.submit_date, original.status,
                       r.id AS previous_report_id,
                       COALESCE(r.good_count, 0) AS previous_good_count,
                       COALESCE(r.bad_count, 0) AS previous_bad_count,
                       COALESCE(r.payout_amount, 0) AS previous_payout,
                       COALESCE(r.payout_status, 'unpaid') AS previous_payout_status
                FROM accounts a
                JOIN accounts original
                  ON original.id = COALESCE(a.duplicate_of_account_id, a.id)
                LEFT JOIN (
                    SELECT DISTINCT ON (tenant_id, report_date)
                           tenant_id, report_date, id, good_count, bad_count,
                           payout_amount, payout_status
                    FROM reports ORDER BY tenant_id, report_date, id DESC
                ) r ON r.tenant_id = original.tenant_id AND r.report_date = original.submit_date
                WHERE a.email = %s
                ORDER BY a.id DESC
                LIMIT 1
            """, (em_clean,))
            previous = cur.fetchone()
            if not previous:
                # A finalized date accepts no new unique accounts, but duplicate attempts are still logged above.
                cur.execute("""
                    SELECT 1 FROM reports
                    WHERE tenant_id = %s AND report_date = %s
                    LIMIT 1
                """, (tenant_id, s_date))
                if cur.fetchone():
                    skipped += 1
                    continue
            initial_status = "duplicate" if previous else "pending"
            cur.execute("""
                INSERT INTO accounts
                    (tenant_id, batch_id, email, password, submit_date, submit_day,
                     status, duplicate_of_account_id, created_at, order_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                tenant_id, batch_id, em_clean, pw.strip(), s_date, s_day,
                initial_status, previous["id"] if previous else None, created_at, active_order
            ))
            account_id = cur.fetchone()["id"]
            if previous:
                cur.execute("""
                    INSERT INTO duplicate_events (
                        account_id, tenant_id, email, submit_date, previous_account_id,
                        previous_tenant_id, previous_submit_date, previous_status,
                        previous_report_id, previous_good_count, previous_bad_count,
                        previous_payout, previous_payout_status, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    account_id, tenant_id, em_clean, s_date, previous["id"],
                    previous["tenant_id"], previous["submit_date"], previous["status"],
                    previous["previous_report_id"], previous["previous_good_count"],
                    previous["previous_bad_count"], previous["previous_payout"],
                    previous["previous_payout_status"], created_at
                ))
            added += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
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
def get_accounts(tenant_id: Optional[str] = None, submit_date: Optional[str] = None, include_archived: bool = True, admin_view: bool = False) -> List[Dict]:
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
        q += " AND COALESCE(a.archived_at, '') = '' AND a.status != 'archived'"
    q += " ORDER BY a.submit_date DESC, a.id DESC"
    cur.execute(q, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    result = [dict(r) for r in rows]
    # Duplicate status and linkage are deliberately concealed in seller-facing views.
    if not admin_view:
        for row in result:
            if row.get("status") == "duplicate":
                row["status"] = "pending"
                row["defect_reason"] = ""
                row.pop("duplicate_of_account_id", None)
    return result


def dispatch_bulk_report(bad_email_reasons: Dict[str, str], default_reason: str, target_date: str) -> List[Dict]:
    """Backward-compatible safe wrapper: never treats unlisted accounts as Good."""
    bad_map = {
        email.strip().lower(): (reason.strip() if reason and reason.strip() else default_reason)
        for email, reason in (bad_email_reasons or {}).items() if email and email.strip()
    }
    update_account_verification(target_date, [], bad_map)
    ok, message, results = dispatch_verified_reports(target_date)
    if ok:
        return results
    return [{
        "seller": "Verification pending",
        "status": "pending_verification",
        "already_dispatched": False,
        "message": message
    }]


def get_date_verification_summary(target_date: str) -> Dict:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) AS total_count,
               COUNT(DISTINCT tenant_id) AS seller_count,
               COUNT(*) FILTER (
                   WHERE status IN ('pending', 'archived')
                     AND NOT EXISTS (
                         SELECT 1 FROM reports r
                         WHERE r.tenant_id = accounts.tenant_id
                           AND r.report_date = accounts.submit_date
                     )
               ) AS pending_count,
               COUNT(*) FILTER (WHERE status = 'good') AS good_count,
               COUNT(*) FILTER (WHERE status = 'returned') AS bad_count,
               COUNT(*) FILTER (WHERE status = 'duplicate') AS duplicate_count
        FROM accounts
        WHERE submit_date = %s
    """, (target_date,))
    row = cur.fetchone() or {}
    cur.close()
    conn.close()
    return {key: int(row.get(key) or 0) for key in (
        "total_count", "seller_count", "pending_count",
        "good_count", "bad_count", "duplicate_count"
    )}


def update_account_verification(
    target_date: str,
    good_emails: List[str],
    bad_email_reasons: Dict[str, str]
) -> Dict:
    """Save partial verification only; unlisted accounts remain pending and no reports are created."""
    good_set = {email.strip().lower() for email in (good_emails or []) if email and email.strip()}
    bad_map = {
        email.strip().lower(): (reason.strip() if reason and reason.strip() else "Returned / Bad")
        for email, reason in (bad_email_reasons or {}).items() if email and email.strip()
    }
    good_set -= set(bad_map)
    conn = get_conn()
    cur = conn.cursor()
    good_updated = 0
    bad_updated = 0
    try:
        # Same date lock is also used by final dispatch; progress cannot race with report creation.
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (target_date,))
        for email in good_set:
            cur.execute("""
                UPDATE accounts AS a
                SET status = 'good', defect_reason = ''
                WHERE a.submit_date = %s AND a.email = %s
                  AND a.status NOT IN ('duplicate', 'archived')
                  AND NOT EXISTS (
                      SELECT 1 FROM reports r
                      WHERE r.tenant_id = a.tenant_id AND r.report_date = a.submit_date
                  )
            """, (target_date, email))
            good_updated += cur.rowcount
        for email, reason in bad_map.items():
            cur.execute("""
                UPDATE accounts AS a
                SET status = 'returned', defect_reason = %s
                WHERE a.submit_date = %s AND a.email = %s
                  AND a.status NOT IN ('duplicate', 'archived')
                  AND NOT EXISTS (
                      SELECT 1 FROM reports r
                      WHERE r.tenant_id = a.tenant_id AND r.report_date = a.submit_date
                  )
            """, (reason, target_date, email))
            bad_updated += cur.rowcount
        conn.commit()
        st.cache_data.clear()
        return {
            "good_updated": good_updated,
            "bad_updated": bad_updated,
            "unmatched_emails": max(0, len(good_set) + len(bad_map) - good_updated - bad_updated)
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def dispatch_verified_reports(target_date: str) -> Tuple[bool, str, List[Dict]]:
    """Finalize all sellers for a date only after every non-duplicate account is checked."""
    day_name = datetime.strptime(target_date, "%Y-%m-%d").strftime("%A")
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    cur = conn.cursor()
    results = []
    try:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (target_date,))
        cur.execute("""
            SELECT DISTINCT a.tenant_id, u.name, u.custom_rate, u.whatsapp
            FROM accounts a
            JOIN users u ON u.tenant_id = a.tenant_id
            WHERE a.submit_date = %s
            ORDER BY u.name
        """, (target_date,))
        sellers_in_date = cur.fetchall()
        if not sellers_in_date:
            conn.rollback()
            return False, "Is date par koi seller account submission nahi mili.", []

        seller_work = []
        for seller in sellers_in_date:
            tid = seller["tenant_id"]
            cur.execute("""
                SELECT id, payout_amount, good_count, bad_count, total_count
                FROM reports
                WHERE tenant_id = %s AND report_date = %s
                ORDER BY id DESC LIMIT 1
            """, (tid, target_date))
            existing = cur.fetchone()
            if existing:
                results.append({
                    "seller": seller["name"], "tenant_id": tid,
                    "total": existing["total_count"], "good": existing["good_count"],
                    "bad": existing["bad_count"], "payout": float(existing["payout_amount"]),
                    "status": "already_dispatched", "already_dispatched": True,
                    "report_id": existing["id"], "whatsapp": seller["whatsapp"],
                    "message": f'Report #{existing["id"]} pehle se maujood hai; dobara create nahi hui.'
                })
                continue

            cur.execute("""
                SELECT id, email, status, defect_reason
                FROM accounts
                WHERE tenant_id = %s AND submit_date = %s
                ORDER BY id FOR UPDATE
            """, (tid, target_date))
            account_rows = cur.fetchall()
            pending_rows = [a for a in account_rows if a["status"] in ("pending", "archived")]
            if pending_rows:
                conn.rollback()
                return (
                    False,
                    f'{seller["name"]} ke {len(pending_rows)} accounts abhi verify nahi hue. Pehle progress save karein; final reports abhi dispatch nahi hongi.',
                    []
                )
            seller_work.append((seller, account_rows))

        for seller, account_rows in seller_work:
            tid = seller["tenant_id"]
            good_count = sum(1 for a in account_rows if a["status"] == "good")
            returned_rows = [a for a in account_rows if a["status"] == "returned"]
            duplicate_rows = [a for a in account_rows if a["status"] == "duplicate"]
            bad_count = len(returned_rows) + len(duplicate_rows)
            total_count = len(account_rows)
            rate = float(seller["custom_rate"])
            payout = round(good_count * rate, 2)
            report_status = "has_defects" if bad_count else "all_good"
            bad_lines = [
                f'{a["email"]} — {a["defect_reason"] or "Returned / Bad"}'
                for a in returned_rows
            ]
            if bad_count == 0:
                message = f"All Good! ({target_date} - {day_name}) aapke tamam {total_count} accounts clear hain. Admin se report/payment le lein."
            else:
                message = f"Report ({target_date} - {day_name}): Total {total_count} | Good: {good_count} | Returned/Bad: {bad_count}."
            cur.execute("""
                INSERT INTO reports (
                    tenant_id, report_date, report_day, total_count, good_count,
                    bad_count, rate_applied, payout_amount, status, message,
                    bad_emails_json, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                tid, target_date, day_name, total_count, good_count, bad_count,
                rate, payout, report_status, message, "\n".join(bad_lines), now
            ))
            report_id = cur.fetchone()["id"]
            results.append({
                "seller": seller["name"], "tenant_id": tid,
                "total": total_count, "good": good_count, "bad": bad_count,
                "payout": payout, "status": report_status,
                "already_dispatched": False, "report_id": report_id,
                "whatsapp": seller["whatsapp"], "message": message
            })

        conn.commit()
        st.cache_data.clear()
        created = sum(1 for item in results if not item.get("already_dispatched"))
        skipped = len(results) - created
        return True, f"{created} seller reports create hui hain; {skipped} existing reports safely skip hui.", results
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()



def get_active_order_number() -> str:
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT active_order_number FROM order_number_settings WHERE id = 1")
    row = cur.fetchone(); cur.close(); conn.close()
    return str(row["active_order_number"]) if row else "1"


def set_active_order_number(order_number: str) -> Tuple[bool, str]:
    value = (order_number or "").strip()
    if not value or len(value) > 40:
        return False, "Order Number 1 se 40 characters ka hona chahiye."
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn(); cur = conn.cursor()
    try:
        cur.execute("UPDATE order_number_settings SET active_order_number = %s, updated_at = %s WHERE id = 1", (value, now))
        conn.commit(); st.cache_data.clear()
        return True, f"Active Order Number ab {value} hai. Purane accounts ka number change nahi hoga."
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close(); conn.close()


def get_latest_submission_order(tenant_id: str, target_date: str) -> Optional[str]:
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT order_number FROM accounts WHERE tenant_id = %s AND submit_date = %s ORDER BY id DESC LIMIT 1", (tenant_id, target_date))
    row = cur.fetchone(); cur.close(); conn.close()
    return str(row["order_number"]) if row else None


def get_order_numbers() -> List[str]:
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT DISTINCT order_number FROM accounts ORDER BY order_number")
    rows = [str(r["order_number"]) for r in cur.fetchall()]
    cur.close(); conn.close()
    return rows


def get_order_accounts(order_number: str) -> List[Dict]:
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        SELECT a.id, a.tenant_id, u.name AS seller_name, u.whatsapp, u.custom_rate,
               a.submit_date, a.email, a.status, a.defect_reason, a.order_number
        FROM accounts a JOIN users u ON u.tenant_id = a.tenant_id
        WHERE a.order_number = %s ORDER BY a.submit_date, u.name, a.id
    """, (order_number,))
    rows = [dict(r) for r in cur.fetchall()]
    cur.close(); conn.close()
    for row in rows:
        if row["status"] == "duplicate":
            row["status"] = "pending"
            row["defect_reason"] = ""
    return rows


def apply_order_bad_reasons(order_number: str, bad_reasons: Dict[str, str]) -> Dict:
    """Pasted bad email reasons are preserved verbatim; other non-duplicate order accounts become Good."""
    clean = {e.strip().lower(): (r or "").strip() for e, r in (bad_reasons or {}).items() if e.strip()}
    conn = get_conn(); cur = conn.cursor()
    try:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("ORDER:" + order_number,))
        cur.execute("SELECT id, email, status FROM accounts WHERE order_number = %s FOR UPDATE", (order_number,))
        rows = cur.fetchall()
        known = {r["email"].lower() for r in rows}
        matched = set()
        for row in rows:
            if row["status"] in ("duplicate", "archived"):
                continue
            reason = clean.get(row["email"].lower())
            if reason:
                cur.execute("UPDATE accounts SET status = 'returned', defect_reason = %s WHERE id = %s", (reason, row["id"]))
                matched.add(row["email"].lower())
            else:
                cur.execute("UPDATE accounts SET status = 'good', defect_reason = '' WHERE id = %s", (row["id"],))
        conn.commit(); st.cache_data.clear()
        return {"good_count": sum(1 for r in rows if r["status"] not in ("duplicate","archived") and r["email"].lower() not in clean),
                "bad_count": len(matched), "unmatched": sorted(set(clean)-known)}
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close(); conn.close()



def apply_order_statuses(order_number: str, statuses: Dict[str, Dict[str, str]]) -> Dict:
    """Apply explicit Good/Bad statuses for every non-duplicate account in an order."""
    clean = {}
    for email, item in (statuses or {}).items():
        key = (email or "").strip().lower()
        status = (item.get("status") or "").strip().lower()
        reason = (item.get("reason") or "").strip()
        if not key or status not in ("good", "returned"):
            continue
        if status == "returned" and not reason:
            continue
        clean[key] = {"status": status, "reason": reason}

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("ORDER:" + order_number,))
        cur.execute("SELECT id, email, status FROM accounts WHERE order_number = %s FOR UPDATE", (order_number,))
        rows = cur.fetchall()
        known = {row["email"].lower() for row in rows}
        editable = [row for row in rows if row["status"] not in ("duplicate", "archived")]
        unmatched = sorted(set(clean) - known)
        missing = sorted(row["email"] for row in editable if row["email"].lower() not in clean)
        if unmatched or missing:
            conn.rollback()
            return {"good_count": 0, "bad_count": 0, "unmatched": unmatched, "missing": missing}

        good_count = 0
        bad_count = 0
        for row in editable:
            item = clean[row["email"].lower()]
            if item["status"] == "good":
                cur.execute("UPDATE accounts SET status = 'good', defect_reason = '' WHERE id = %s", (row["id"],))
                good_count += 1
            else:
                cur.execute("UPDATE accounts SET status = 'returned', defect_reason = %s WHERE id = %s", (item["reason"], row["id"]))
                bad_count += 1
        conn.commit()
        st.cache_data.clear()
        return {"good_count": good_count, "bad_count": bad_count, "unmatched": [], "missing": []}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def get_order_dispatch_dashboard(order_number: str) -> List[Dict]:
    """Return only reports belonging to the currently active dashboard cycle."""
    conn = get_conn()
    cur = conn.cursor()
    _ensure_order_dispatch_schema(cur)
    cur.execute("""
        SELECT id FROM order_dispatch_batches
        WHERE order_number = %s AND status = 'active'
        ORDER BY id DESC LIMIT 1
    """, (order_number,))
    batch = cur.fetchone()
    if not batch:
        cur.close(); conn.close()
        return []
    cur.execute("""
        SELECT r.id AS report_id, u.name AS seller, r.report_date AS date,
               r.total_count AS total, r.good_count AS good, r.bad_count AS bad,
               r.rate_applied AS rate, r.payout_amount AS payout,
               r.status, r.payout_status
        FROM reports r JOIN users u ON u.tenant_id = r.tenant_id
        WHERE r.dispatch_batch_id = %s
        ORDER BY r.report_date, u.name, r.id
    """, (batch["id"],))
    rows = [dict(row) for row in cur.fetchall()]
    cur.close(); conn.close()
    return rows


def reset_order_dispatch_dashboard(order_number: str) -> Tuple[bool, str]:
    """Close the selected order's current dashboard cycle and start a clean one; keep history."""
    conn = get_conn()
    cur = conn.cursor()
    _ensure_order_dispatch_schema(cur)
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("ORDER-DISPATCH:" + order_number,))
        cur.execute("""
            SELECT id FROM order_dispatch_batches
            WHERE order_number = %s AND status = 'active'
            ORDER BY id DESC LIMIT 1 FOR UPDATE
        """, (order_number,))
        active = cur.fetchone()
        if active:
            old_batch_id = active["id"]
            cur.execute("""
                UPDATE order_dispatch_batches SET status = 'reset', reset_at = %s
                WHERE id = %s
            """, (now, old_batch_id))
            # Preserve old reports for history, but prevent an unpaid superseded cycle
            # from being counted again in the seller's available payout balance.
            cur.execute("""
                UPDATE reports SET payout_status = 'superseded'
                WHERE dispatch_batch_id = %s AND payout_status = 'unpaid'
            """, (old_batch_id,))
        cur.execute("""
            INSERT INTO order_dispatch_batches (order_number, status, created_at)
            VALUES (%s, 'active', %s)
        """, (order_number, now))
        conn.commit()
        st.cache_data.clear()
        return True, f"Order #{order_number} ka live dashboard reset ho gaya. Purani reports history mein محفوظ hain."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def dispatch_order_reports(order_number: str) -> Tuple[bool, str, List[Dict]]:
    """Create one date-specific report per seller within an Admin-selected order number."""
    conn = get_conn(); cur = conn.cursor()
    _ensure_order_dispatch_schema(cur)
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    try:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("ORDER-DISPATCH:" + order_number,))
        cur.execute("""
            SELECT id FROM order_dispatch_batches
            WHERE order_number = %s AND status = 'active'
            ORDER BY id DESC LIMIT 1 FOR UPDATE
        """, (order_number,))
        active_batch = cur.fetchone()
        if active_batch:
            batch_id = active_batch["id"]
        else:
            cur.execute("""
                INSERT INTO order_dispatch_batches (order_number, status, created_at)
                VALUES (%s, 'active', %s) RETURNING id
            """, (order_number, now))
            batch_id = cur.fetchone()["id"]
        cur.execute("""
            SELECT a.tenant_id, u.name AS seller_name, u.custom_rate, u.whatsapp,
                   a.submit_date, a.email, a.status, a.defect_reason
            FROM accounts a JOIN users u ON u.tenant_id = a.tenant_id
            WHERE a.order_number = %s
            ORDER BY a.submit_date, u.name, a.id
            FOR UPDATE OF a
        """, (order_number,))
        rows = cur.fetchall()
        if not rows:
            return False, "Is Order Number ke accounts nahi mile.", []
        groups = {}
        for row in rows:
            key = (row["tenant_id"], row["submit_date"])
            groups.setdefault(key, {"seller": row["seller_name"], "rate": float(row["custom_rate"]),
                                    "whatsapp": row["whatsapp"], "rows": []})
            groups[key]["rows"].append(row)
        results = []
        for (tenant_id, target_date), item in groups.items():
            cur.execute("SELECT id FROM reports WHERE tenant_id = %s AND report_date = %s AND order_number = %s AND dispatch_batch_id = %s LIMIT 1",
                        (tenant_id, target_date, order_number, batch_id))
            existing = cur.fetchone()
            if existing:
                results.append({"seller": item["seller"], "date": target_date, "order_number": order_number,
                                "status": "Already sent", "report_id": existing["id"]})
                continue
            account_rows = item["rows"]
            normal_rows = [x for x in account_rows if x["status"] not in ("duplicate", "archived")]
            pending = [x for x in normal_rows if x["status"] == "pending"]
            if pending:
                conn.rollback()
                return False, f'{item["seller"]} ke {len(pending)} accounts abhi Pending hain. Pehle Order Report box se reasons/status save karein.', []
            good = [x for x in normal_rows if x["status"] == "good"]
            bad = [x for x in normal_rows if x["status"] == "returned"]
            total_count = len(account_rows)
            payout = round(len(good) * item["rate"], 2)
            bad_lines = [f'{x["email"]} — {x["defect_reason"]}' for x in bad]
            report_status = "has_defects" if bad else "all_good"
            message = (f"Order #{order_number} · {target_date}: Total {total_count} | Good {len(good)} | Bad {len(bad)} | Payment PKR {payout:,.2f}.")
            cur.execute("""
                INSERT INTO reports (tenant_id, report_date, report_day, total_count, good_count,
                    bad_count, rate_applied, payout_amount, status, message, bad_emails_json, created_at, order_number, dispatch_batch_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
            """, (tenant_id, target_date, datetime.strptime(target_date, "%Y-%m-%d").strftime("%A"),
                  total_count, len(good), len(bad), item["rate"], payout, report_status,
                  message, "\n".join(bad_lines), now, order_number, batch_id))
            report_id = cur.fetchone()["id"]
            seller_lines = [f'{x["email"]} | Good' for x in good] + [f'{x["email"]} | {x["defect_reason"]}' for x in bad]
            cur.execute("""
                INSERT INTO seller_broadcast_reports
                    (tenant_id, report_date, report_day, status_filter, title, account_lines, account_count, created_at, dispatch_batch_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (tenant_id, target_date, datetime.strptime(target_date, "%Y-%m-%d").strftime("%A"),
                  "Order " + order_number, f"Order #{order_number} Account Report",
                  "\n".join(seller_lines), len(seller_lines), now, batch_id))
            results.append({"seller": item["seller"], "date": target_date, "total": total_count,
                            "good": len(good), "bad": len(bad), "rate": item["rate"], "payout": payout,
                            "whatsapp": item["whatsapp"], "report_id": report_id, "status": "Sent"})
        conn.commit(); st.cache_data.clear()
        return True, f"Order #{order_number}: {len(results)} seller/date reports processed.", results
    except Exception:
        conn.rollback(); raise
    finally:
        cur.close(); conn.close()


def get_seller_broadcast_preview(target_date: str, status_filter: str = "All statuses") -> List[Dict]:
    allowed = {"All statuses", "Good", "Bad / Returned", "Pending", "Duplicate", "Archived"}
    if status_filter not in allowed:
        raise ValueError("Invalid account status filter.")
    conn = get_conn()
    cur = conn.cursor()
    q = """
        SELECT a.tenant_id, u.name AS seller_name, a.email, a.status, a.defect_reason
        FROM accounts a
        JOIN users u ON u.tenant_id = a.tenant_id
        WHERE u.role = 'seller' AND a.submit_date = %s
    """
    params = [target_date]
    if status_filter == "Good":
        q += " AND a.status = 'good'"
    elif status_filter == "Bad / Returned":
        q += " AND a.status = 'returned'"
    elif status_filter == "Pending":
        q += " AND a.status = 'pending'"
    elif status_filter == "Duplicate":
        q += " AND a.status = 'duplicate'"
    elif status_filter == "Archived":
        q += " AND a.status = 'archived'"
    q += " ORDER BY u.name, a.id"
    cur.execute(q, params)
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    # Keep duplicate detection private: sellers see duplicate rows as Pending.
    for row in rows:
        if row.get("status") == "duplicate":
            row["status"] = "pending"
            row["defect_reason"] = ""
    return rows


def send_seller_broadcast_report(target_date: str, status_filter: str = "All statuses") -> Tuple[bool, str, List[Dict]]:
    rows = get_seller_broadcast_preview(target_date, status_filter)
    if not rows:
        return False, "Is date/status filter ke liye koi account nahi mila. Koi report send nahi hui.", []
    day_name = datetime.strptime(target_date, "%Y-%m-%d").strftime("%A")
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    grouped = {}
    for row in rows:
        grouped.setdefault(row["tenant_id"], {"seller": row["seller_name"], "lines": []})
        status = (row.get("status") or "pending").replace("_", " ").title()
        reason = (row.get("defect_reason") or "").strip()
        line = f'{row["email"]} | {status}' + (f' | {reason}' if reason else '')
        grouped[row["tenant_id"]]["lines"].append(line)

    conn = get_conn()
    cur = conn.cursor()
    sent = []
    try:
        for tenant_id, item in grouped.items():
            account_lines = "\n".join(item["lines"])
            title = f"Account Report - {target_date} ({status_filter})"
            cur.execute("""
                INSERT INTO seller_broadcast_reports (
                    tenant_id, report_date, report_day, status_filter,
                    title, account_lines, account_count, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (tenant_id, target_date, day_name, status_filter, title,
                  account_lines, len(item["lines"]), now))
            report_id = cur.fetchone()["id"]
            sent.append({"seller": item["seller"], "account_count": len(item["lines"]), "report_id": report_id})
        conn.commit()
        st.cache_data.clear()
        return True, f"{len(sent)} sellers ko {len(rows)} accounts ki report send ho gayi.", sent
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@st.cache_data(ttl=10, show_spinner=False)
def get_seller_broadcast_reports(tenant_id: str) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, report_date, report_day, status_filter, title,
               account_lines, account_count, created_at
        FROM seller_broadcast_reports
        WHERE tenant_id = %s
        ORDER BY id DESC
    """, (tenant_id,))
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows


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
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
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
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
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
    """Hide a completed day from the seller's active list without changing its audit statuses."""
    conn = get_conn()
    cur = conn.cursor()
    try:
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE accounts SET archived_at = %s
            WHERE tenant_id = %s AND submit_date = %s AND COALESCE(archived_at, '') = ''
        """, (now, tenant_id, target_date))
        conn.commit()
        st.cache_data.clear()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# ---------- SELLER ↔ ADMIN CHAT ----------
def get_seller_chat_messages(tenant_id: str) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, tenant_id, sender_tenant_id, sender_role, sender_name, message, created_at
        FROM seller_chat_messages
        WHERE tenant_id = %s
        ORDER BY id ASC
    """, (tenant_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def send_seller_chat_message(
    tenant_id: str, sender_tenant_id: str, sender_role: str, message: str
) -> Tuple[bool, str]:
    clean_message = (message or "").strip()
    if not clean_message:
        return False, "Message khali nahi ho sakta."
    if sender_role not in ("seller", "admin"):
        return False, "Invalid sender role."
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT name, role FROM users WHERE tenant_id = %s", (sender_tenant_id,))
        sender = cur.fetchone()
        cur.execute("SELECT tenant_id FROM users WHERE tenant_id = %s AND role = 'seller'", (tenant_id,))
        seller = cur.fetchone()
        if not sender or sender["role"] != sender_role or not seller:
            conn.rollback()
            return False, "Chat access verify nahi ho saka."
        if sender_role == "seller" and sender_tenant_id != tenant_id:
            conn.rollback()
            return False, "Seller sirf apni chat mein message bhej sakta hai."
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO seller_chat_messages
                (tenant_id, sender_tenant_id, sender_role, sender_name, message, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (tenant_id, sender_tenant_id, sender_role, sender["name"], clean_message, now))
        conn.commit()
        return True, "Message send ho gaya."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# ---------- ADMIN-ONLY REPORT SHARING ----------
@st.cache_data(ttl=15, show_spinner=False)
def get_admins() -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT tenant_id, name, email, created_at FROM users WHERE role = 'admin' ORDER BY name")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def create_admin_account(name: str, email: str, password: str) -> Tuple[bool, str]:
    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    if not clean_name or not clean_email or not password:
        return False, "Name, email aur password required hain."
    if len(password) < 8:
        return False, "Admin password kam az kam 8 characters ka hona chahiye."
    now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
    tenant_id = "TENANT-ADM-" + secrets.token_hex(8).upper()
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, created_at)
            VALUES (%s, %s, %s, %s, 'admin', 0.0, %s)
        """, (tenant_id, clean_name, clean_email, hash_password(password), now))
        conn.commit()
        st.cache_data.clear()
        return True, "Admin account create ho gaya. Ab woh Admin Panel se login kar sakta hai."
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Ye email pehle se registered hai."
    finally:
        cur.close()
        conn.close()


def send_admin_report(
    sender_tenant_id: str,
    recipient_tenant_id: str,
    title: str,
    message: str = "",
    attachment_name: str = "",
    attachment_data: Optional[bytes] = None
) -> Tuple[bool, str]:
    clean_title = (title or "").strip()
    if not clean_title:
        return False, "Report title required hai."
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT tenant_id FROM users WHERE tenant_id = %s AND role = 'admin'", (sender_tenant_id,))
        sender = cur.fetchone()
        cur.execute("SELECT tenant_id FROM users WHERE tenant_id = %s AND role = 'admin'", (recipient_tenant_id,))
        recipient = cur.fetchone()
        if not sender or not recipient:
            conn.rollback()
            return False, "Sirf admin accounts ke darmiyan reports share ho sakti hain."
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO admin_reports (
                sender_tenant_id, recipient_tenant_id, title, message,
                attachment_name, attachment_data, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            sender_tenant_id, recipient_tenant_id, clean_title,
            (message or "").strip(), attachment_name or "", attachment_data, now
        ))
        conn.commit()
        get_admin_reports.clear()
        return True, "Report doosre admin ko send ho gayi."
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@st.cache_data(ttl=5, show_spinner=False)
def get_admin_reports(admin_tenant_id: str) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.*, s.name AS sender_name, recipient.name AS recipient_name
        FROM admin_reports r
        JOIN users s ON s.tenant_id = r.sender_tenant_id AND s.role = 'admin'
        JOIN users recipient ON recipient.tenant_id = r.recipient_tenant_id AND recipient.role = 'admin'
        WHERE r.recipient_tenant_id = %s OR r.sender_tenant_id = %s
        ORDER BY r.id DESC
    """, (admin_tenant_id, admin_tenant_id))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def mark_admin_report_read(report_id: int, recipient_tenant_id: str) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    try:
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE admin_reports SET read_at = %s
            WHERE id = %s AND recipient_tenant_id = %s AND read_at = ''
        """, (now, report_id, recipient_tenant_id))
        changed = cur.rowcount > 0
        conn.commit()
        if changed:
            get_admin_reports.clear()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# ---------- ADMIN-ONLY DUPLICATE ALERTS & DATE ARCHIVE ----------
@st.cache_data(ttl=10, show_spinner=False)
def get_duplicate_events(tenant_id: Optional[str] = None, unreviewed_only: bool = False) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    query = """
        SELECT d.*, current_seller.name AS seller_name, current_seller.whatsapp AS seller_whatsapp,
               previous_seller.name AS previous_seller_name,
               CASE
                   WHEN previous_account.status = 'archived' AND previous_report.id IS NOT NULL
                   THEN CASE
                       WHEN POSITION(d.email IN COALESCE(previous_report.bad_emails_json, '')) > 0
                       THEN 'returned' ELSE 'good'
                   END
                   ELSE COALESCE(previous_account.status, d.previous_status)
               END AS latest_previous_status,
               COALESCE(previous_report.id, d.previous_report_id) AS latest_previous_report_id,
               COALESCE(previous_report.good_count, d.previous_good_count) AS latest_previous_good_count,
               COALESCE(previous_report.bad_count, d.previous_bad_count) AS latest_previous_bad_count,
               COALESCE(previous_report.payout_amount, d.previous_payout) AS latest_previous_payout,
               COALESCE(previous_report.payout_status, d.previous_payout_status) AS latest_previous_payout_status
        FROM duplicate_events d
        JOIN users current_seller ON current_seller.tenant_id = d.tenant_id
        JOIN users previous_seller ON previous_seller.tenant_id = d.previous_tenant_id
        LEFT JOIN accounts previous_account ON previous_account.id = d.previous_account_id
        LEFT JOIN (
            SELECT DISTINCT ON (tenant_id, report_date)
                   tenant_id, report_date, id, good_count, bad_count,
                   payout_amount, payout_status, bad_emails_json
            FROM reports ORDER BY tenant_id, report_date, id DESC
        ) previous_report
          ON previous_report.tenant_id = d.previous_tenant_id
         AND previous_report.report_date = d.previous_submit_date
        WHERE 1=1
    """
    params = []
    if tenant_id:
        query += " AND d.tenant_id = %s"
        params.append(tenant_id)
    if unreviewed_only:
        query += " AND COALESCE(d.reviewed_at, '') = ''"
    query += " ORDER BY d.id DESC"
    try:
        cur.execute(query, params)
        rows = cur.fetchall()
    except (psycopg2.errors.UndefinedTable, psycopg2.errors.UndefinedColumn):
        conn.rollback()
        cur.close()
        conn.close()
        init_db()
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def mark_duplicate_event_reviewed(event_id: int) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    try:
        now = datetime.now(PKT).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE duplicate_events SET reviewed_at = %s
            WHERE id = %s AND COALESCE(reviewed_at, '') = ''
        """, (now, event_id))
        changed = cur.rowcount > 0
        conn.commit()
        st.cache_data.clear()
        return changed
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@st.cache_data(ttl=10, show_spinner=False)
def get_daily_archive(target_date: str = "ALL") -> List[Dict]:
    """Historical seller/date rollup derived from immutable dated account/report rows."""
    conn = get_conn()
    cur = conn.cursor()
    query = """
        SELECT a.submit_date, a.tenant_id, u.name AS seller_name, u.whatsapp,
               COUNT(*) AS total_count,
               CASE WHEN COUNT(*) FILTER (WHERE a.status = 'archived') > 0
                    THEN COALESCE(MAX(r.good_count), 0)
                    ELSE COUNT(*) FILTER (WHERE a.status = 'good') END AS good_count,
               CASE WHEN COUNT(*) FILTER (WHERE a.status = 'archived') > 0
                    THEN COALESCE(MAX(r.bad_count), 0)
                    ELSE COUNT(*) FILTER (WHERE a.status = 'returned') END AS bad_count,
               COUNT(*) FILTER (WHERE a.status = 'duplicate') AS duplicate_count,
               COUNT(*) FILTER (WHERE a.status = 'pending') AS pending_count,
               COALESCE(MAX(r.payout_amount), 0) AS payout_amount,
               COALESCE(MAX(r.payout_status), 'unpaid') AS payout_status,
               MAX(r.id) AS report_id
        FROM accounts a
        JOIN users u ON u.tenant_id = a.tenant_id
        LEFT JOIN reports r ON r.tenant_id = a.tenant_id AND r.report_date = a.submit_date
        WHERE 1=1
    """
    params = []
    if target_date and target_date != "ALL":
        query += " AND a.submit_date = %s"
        params.append(target_date)
    query = query.replace(
        "LEFT JOIN reports r ON r.tenant_id = a.tenant_id AND r.report_date = a.submit_date",
        """LEFT JOIN (
            SELECT DISTINCT ON (tenant_id, report_date)
                   tenant_id, report_date, id, good_count, bad_count,
                   payout_amount, payout_status
            FROM reports ORDER BY tenant_id, report_date, id DESC
        ) r ON r.tenant_id = a.tenant_id AND r.report_date = a.submit_date"""
    )
    query += " GROUP BY a.submit_date, a.tenant_id, u.name, u.whatsapp ORDER BY a.submit_date DESC, u.name"
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def get_report_account_lists(tenant_id: str, report_date: str) -> Dict:
    """Return seller-visible Good/Bad lists, including legacy rows archived by older app versions."""
    accounts = get_accounts(tenant_id=tenant_id, submit_date=report_date, include_archived=True)
    reports = get_reports(tenant_id=tenant_id, report_date=report_date)
    report = reports[0] if reports else {}
    bad_reasons = {}
    for line in (report.get("bad_emails_json") or "").splitlines():
        if not line.strip():
            continue
        if " — " in line:
            parts = line.split(" — ", 1)
        elif " | " in line:
            parts = line.split(" | ", 1)
        else:
            parts = [line, ""]
        email = parts[0].strip().lower()
        reason = parts[1].strip() if len(parts) > 1 else "Returned / Bad"
        bad_reasons[email] = reason
    good_emails = []
    bad_lines = []
    for account in accounts:
        email = account["email"]
        status = account["status"]
        if status == "good" or (status == "archived" and email.lower() not in bad_reasons):
            good_emails.append(email)
        elif status == "returned":
            bad_lines.append(f'{email} — {account.get("defect_reason") or bad_reasons.get(email.lower(), "Returned / Bad")}')
        elif status == "archived" and email.lower() in bad_reasons:
            bad_lines.append(f'{email} — {bad_reasons[email.lower()]}')
    return {"good_emails": good_emails, "bad_lines": bad_lines}


@st.cache_data(ttl=10, show_spinner=False)
def get_bad_accounts_for_giving_report(target_date: str, tenant_id: Optional[str] = None) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    query = """
        SELECT a.email, a.defect_reason,
               CASE
                   WHEN a.status = 'archived'
                    AND POSITION(a.email IN COALESCE(r.bad_emails_json, '')) > 0
                   THEN 'returned'
                   ELSE a.status
               END AS status,
               a.submit_date, u.name AS seller_name
        FROM accounts a
        JOIN users u ON u.tenant_id = a.tenant_id
        LEFT JOIN (
            SELECT DISTINCT ON (tenant_id, report_date)
                   tenant_id, report_date, bad_emails_json
            FROM reports ORDER BY tenant_id, report_date, id DESC
        ) r ON r.tenant_id = a.tenant_id AND r.report_date = a.submit_date
        WHERE a.submit_date = %s
          AND (
              a.status IN ('returned', 'duplicate')
              OR (a.status = 'archived' AND POSITION(a.email IN COALESCE(r.bad_emails_json, '')) > 0)
          )
    """
    params = [target_date]
    if tenant_id:
        query += " AND a.tenant_id = %s"
        params.append(tenant_id)
    query += " ORDER BY u.name, a.email"
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]
