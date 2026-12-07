import sqlite3
import json
import datetime

DB_NAME = "accounts.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS accounts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  email TEXT UNIQUE,
                  password TEXT,
                  cookies TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

def save_account(email, password, cookies_list):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    cookies_json = json.dumps(cookies_list)
    try:
        c.execute("INSERT INTO accounts (email, password, cookies) VALUES (?, ?, ?)",
                  (email, password, cookies_json))
        conn.commit()
        print(f"[DB] Saved: {email}")
    except sqlite3.IntegrityError:
        print(f"[DB] Account {email} already exists.")
    conn.close()

def get_all_accounts():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT email, password, cookies FROM accounts ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def auto_delete_old_accounts(days=7):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    limit_date = datetime.datetime.now() - datetime.timedelta(days=days)
    c.execute("DELETE FROM accounts WHERE created_at < ?", (limit_date,))
    deleted = c.rowcount
    conn.commit()
    conn.close()
    return deleted
