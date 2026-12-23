import sqlite3
import hashlib
import secrets
from datetime import datetime
from typing import List, Dict, Optional, Tuple

DB_PATH = "seller_hub_pro.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'seller',
            custom_rate REAL NOT NULL DEFAULT 100.0,
            payout_method TEXT DEFAULT '',
            payout_account TEXT DEFAULT '',
            whatsapp TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            batch_id TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT DEFAULT '',
            submit_date TEXT NOT NULL,
            submit_day TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', -- pending, good, returned, archived
            defect_reason TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            UNIQUE(tenant_id, email, submit_date)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            report_date TEXT NOT NULL,
            report_day TEXT NOT NULL,
            total_count INTEGER NOT NULL,
            good_count INTEGER NOT NULL,
            bad_count INTEGER NOT NULL,
            rate_applied REAL NOT NULL,
            payout_amount REAL NOT NULL,
            status TEXT NOT NULL, -- all_good, has_defects, paid
            message TEXT NOT NULL,
            bad_emails_json TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    # Seed Admin (sirf agar mojood na ho)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("SELECT id FROM users WHERE email = ?", ("admin@sellerhub.pro",))
    if not cur.fetchone():
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, created_at)
            VALUES (?, ?, ?, ?, 'admin', 0.0, ?)
        """, ("TENANT-ADMIN", "Master Admin", "admin@sellerhub.pro", hash_password("admin123"), now))

    # Demo Seller seed
    cur.execute("SELECT id FROM users WHERE email = ?", ("ali@sellerhub.pro",))
    if not cur.fetchone():
        cur.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, payout_method, payout_account, whatsapp, created_at)
            VALUES (?, ?, ?, ?, 'seller', 120.0, 'JazzCash', '0300-1234567', '923001234567', ?)
        """, ("TENANT-SLR-1001", "Ali Raza", "ali@sellerhub.pro", hash_password("seller123"), now))

    conn.commit()
    conn.close()


def register_seller(name: str, email: str, password: str, whatsapp: str = "") -> Tuple[bool, str]:
    conn = get_conn()
    try:
        email = email.strip().lower()
        if email == "admin@sellerhub.pro":
            return False, "Ye email reserved hai."
        tenant_id = f"TENANT-SLR-{secrets.randbelow(9000) + 1000}"
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("""
            INSERT INTO users (tenant_id, name, email, password_hash, role, custom_rate, whatsapp, created_at)
            VALUES (?, ?, ?, ?, 'seller', 100.0, ?, ?)
        """, (tenant_id, name.strip(), email, hash_password(password), whatsapp.strip(), now))
        conn.commit()
        return True, "Account ban gaya! Ab login karein."
    except sqlite3.IntegrityError:
        return False, "Ye email pehle se registered hai."
    finally:
        conn.close()


def authenticate(email: str, password: str, required_role: Optional[str] = None) -> Optional[Dict]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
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
    conn.execute("""
        UPDATE users SET payout_method = ?, payout_account = ?, whatsapp = ?
        WHERE tenant_id = ?
    """, (method.strip(), account.strip(), whatsapp.strip(), tenant_id))
    conn.commit()
    conn.close()


def update_seller_rate(tenant_id: str, rate: float):
    conn = get_conn()
    conn.execute("UPDATE users SET custom_rate = ? WHERE tenant_id = ?", (float(rate), tenant_id))
    conn.commit()
    conn.close()


def get_all_sellers() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users WHERE role = 'seller' ORDER BY name ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_accounts(tenant_id: str, parsed_lines: List[Tuple[str, str]], submit_date: Optional[str] = None) -> Tuple[int, int]:
    now_dt = datetime.now()
    s_date = submit_date or now_dt.strftime("%Y-%m-%d")
    s_day = datetime.strptime(s_date, "%Y-%m-%d").strftime("%A")
    batch_id = f"B-{s_date.replace('-', '')}-{secrets.token_hex(2).upper()}"
    created_at = now_dt.strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    added = 0
    skipped = 0
    for em, pw in parsed_lines:
        em_clean = em.strip().lower()
        if not em_clean or "@" not in em_clean:
            continue
        try:
            conn.execute("""
                INSERT INTO accounts (tenant_id, batch_id, email, password, submit_date, submit_day, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            """, (tenant_id, batch_id, em_clean, pw.strip(), s_date, s_day, created_at))
            added += 1
        except sqlite3.IntegrityError:
            skipped += 1
    conn.commit()
    conn.close()
    return added, skipped


def get_available_dates() -> List[str]:
    conn = get_conn()
    rows = conn.execute("SELECT DISTINCT submit_date FROM accounts ORDER BY submit_date DESC").fetchall()
    conn.close()
    return [r["submit_date"] for r in rows]


def get_accounts(tenant_id: Optional[str] = None, submit_date: Optional[str] = None, include_archived: bool = True) -> List[Dict]:
    conn = get_conn()
    q = """
        SELECT a.*, u.name as seller_name, u.custom_rate, u.whatsapp
        FROM accounts a
        JOIN users u ON a.tenant_id = u.tenant_id
        WHERE 1=1
    """
    params = []
    if tenant_id:
        q += " AND a.tenant_id = ?"
        params.append(tenant_id)
    if submit_date and submit_date != "ALL":
        q += " AND a.submit_date = ?"
        params.append(submit_date)
    if not include_archived:
        q += " AND a.status != 'archived'"
    q += " ORDER BY a.submit_date DESC, a.id DESC"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def dispatch_bulk_report(bad_emails: List[str], reason: str, target_date: str) -> List[Dict]:
    bad_set = {e.strip().lower() for e in bad_emails if e.strip()}
    day_name = datetime.strptime(target_date, "%Y-%m-%d").strftime("%A")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    sellers_in_date = conn.execute("""
        SELECT DISTINCT a.tenant_id, u.name, u.custom_rate, u.whatsapp
        FROM accounts a
        JOIN users u ON a.tenant_id = u.tenant_id
        WHERE a.submit_date = ? AND a.status != 'archived'
    """, (target_date,)).fetchall()

    results = []
    for s in sellers_in_date:
        tid = s["tenant_id"]
        rate = float(s["custom_rate"])
        accs = conn.execute("""
            SELECT id, email FROM accounts
            WHERE tenant_id = ? AND submit_date = ? AND status != 'archived'
        """, (tid, target_date)).fetchall()

        matched_bad = []
        good_ids = []
        bad_ids = []
        for a in accs:
            if a["email"].lower() in bad_set:
                matched_bad.append(a["email"])
                bad_ids.append(a["id"])
            else:
                good_ids.append(a["id"])

        if bad_ids:
            conn.executemany(
                "UPDATE accounts SET status = 'returned', defect_reason = ? WHERE id = ?",
                [(reason, aid) for aid in bad_ids]
            )
        if good_ids:
            conn.executemany(
                "UPDATE accounts SET status = 'good', defect_reason = '' WHERE id = ?",
                [(aid,) for aid in good_ids]
            )

        total_c = len(accs)
        bad_c = len(matched_bad)
        good_c = total_c - bad_c
        payout = round(good_c * rate, 2)
        status = "has_defects" if bad_c > 0 else "all_good"

        if bad_c == 0:
            msg = f"All Good! ({target_date} - {day_name}) aapke tamam {total_c} accounts clear hain. Admin se report/payment le lein."
        else:
            msg = f"Report ({target_date} - {day_name}): Total {total_c} | Good: {good_c} | Returned/Bad: {bad_c} ({reason})."

        conn.execute("""
            INSERT INTO reports (tenant_id, report_date, report_day, total_count, good_count, bad_count, rate_applied, payout_amount, status, message, bad_emails_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (tid, target_date, day_name, total_c, good_c, bad_c, rate, payout, status, msg, "\n".join(matched_bad), now))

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
    conn.close()
    return results


def get_reports(tenant_id: Optional[str] = None, report_date: Optional[str] = None) -> List[Dict]:
    conn = get_conn()
    q = """
        SELECT r.*, u.name as seller_name, u.whatsapp
        FROM reports r
        JOIN users u ON r.tenant_id = u.tenant_id
        WHERE 1=1
    """
    params = []
    if tenant_id:
        q += " AND r.tenant_id = ?"
        params.append(tenant_id)
    if report_date and report_date != "ALL":
        q += " AND r.report_date = ?"
        params.append(report_date)
    q += " ORDER BY r.id DESC"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def archive_seller_day(tenant_id: str, target_date: str):
    """Seller ki screen clean karta hai lekin Admin History mein data safe rakhta hai."""
    conn = get_conn()
    conn.execute("""
        UPDATE accounts SET status = 'archived'
        WHERE tenant_id = ? AND submit_date = ?
    """, (tenant_id, target_date))
    conn.commit()
    conn.close()
