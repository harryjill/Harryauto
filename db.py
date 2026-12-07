import sqlite3
import json
import datetime

DB_NAME = "accounts.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Table para sa mga BUHAY na account
    c.execute('''CREATE TABLE IF NOT EXISTS active_accounts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  email TEXT UNIQUE,
                  password TEXT,
                  cookies TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
                  
    # Table para sa mga SUSPENDED/PATAY na account
    c.execute('''CREATE TABLE IF NOT EXISTS suspended_accounts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  email TEXT,
                  password TEXT,
                  suspended_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
                  
    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('is_running', 'False')")
    conn.commit()
    conn.close()

def set_status(status):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE settings SET value = ? WHERE key = 'is_running'", (str(status),))
    conn.commit()
    conn.close()

def get_status():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key = 'is_running'")
    row = c.fetchone()
    conn.close()
    return row[0] == 'True' if row else False

def save_active_account(email, password, cookies_list):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    cookies_json = json.dumps(cookies_list)
    try:
        c.execute("INSERT INTO active_accounts (email, password, cookies) VALUES (?, ?, ?)",
                  (email, password, cookies_json))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()

def get_active_accounts():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, email, password, cookies FROM active_accounts ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def get_suspended_accounts():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, email, password, suspended_at FROM suspended_accounts ORDER BY suspended_at DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def move_to_suspended(email, password):
    """Ililipat ang account sa suspended table at tatanggalin sa active."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO suspended_accounts (email, password) VALUES (?, ?)", (email, password))
    c.execute("DELETE FROM active_accounts WHERE email = ?", (email,))
    conn.commit()
    conn.close()
    print(f"[DB] Moved to Suspended: {email}")

def delete_active_account(acc_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM active_accounts WHERE id = ?", (acc_id,))
    conn.commit()
    conn.close()
