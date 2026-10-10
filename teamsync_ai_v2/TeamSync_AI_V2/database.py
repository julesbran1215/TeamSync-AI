import os, sqlite3, secrets, hashlib, hmac
from pathlib import Path
DB = Path(os.getenv('TEAMSYNC_DB', Path(__file__).with_name('teamsync.sqlite3')))
ROLES = ('admin','manager','employee')
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id), name TEXT NOT NULL, email TEXT NOT NULL COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','manager','employee')), manager_id INTEGER REFERENCES users(id), UNIQUE(company_id,email));
        CREATE TABLE IF NOT EXISTS invites(id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id), code_hash TEXT UNIQUE NOT NULL, role TEXT NOT NULL CHECK(role IN ('manager','employee')), manager_id INTEGER REFERENCES users(id), expires_at TEXT NOT NULL, redeemed_at TEXT);
        CREATE TABLE IF NOT EXISTS preferences(user_id INTEGER PRIMARY KEY REFERENCES users(id), communication TEXT NOT NULL DEFAULT '', support TEXT NOT NULL DEFAULT '', share_with_manager INTEGER NOT NULL DEFAULT 0);
        ''')
def hash_password(password):
    salt=secrets.token_bytes(16); dk=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,350000)
    return 'pbkdf2_sha256$350000$'+salt.hex()+'$'+dk.hex()
def verify(password,stored):
    try:
        _, rounds, salt, digest=stored.split('$')
        test=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),int(rounds))
        return hmac.compare_digest(test,bytes.fromhex(digest))
    except (ValueError,TypeError): return False
def register_company(company,name,email,password):
    with connect() as c:
        cur=c.execute('INSERT INTO companies(name) VALUES(?)',(company.strip(),)); cid=cur.lastrowid
        c.execute('INSERT INTO users(company_id,name,email,password_hash,role) VALUES(?,?,?,?,?)',(cid,name.strip(),email.strip().lower(),hash_password(password),'admin'))
def authenticate(company_id,email,password):
    with connect() as c:
        u=c.execute('SELECT * FROM users WHERE company_id=? AND email=?',(company_id,email.strip().lower())).fetchone()
        return dict(u) if u and verify(password,u['password_hash']) else None
def companies():
    with connect() as c: return [dict(r) for r in c.execute('SELECT id,name FROM companies ORDER BY name')]
def users_for_company(cid):
    with connect() as c: return [dict(r) for r in c.execute('SELECT id,name,email,role,manager_id FROM users WHERE company_id=? ORDER BY name',(cid,))]
def create_invite(cid,role,manager_id=None):
    if role not in ('manager','employee'): raise ValueError('Invalid role')
    token=secrets.token_urlsafe(24)
    with connect() as c:
        if manager_id is not None:
            manager=c.execute('SELECT 1 FROM users WHERE id=? AND company_id=? AND role=?',(manager_id,cid,'manager')).fetchone()
            if not manager: raise ValueError('Manager not found in this company')
        c.execute("INSERT INTO invites(company_id,code_hash,role,manager_id,expires_at) VALUES(?,?,?,?,datetime('now','+2 days'))",(cid,hashlib.sha256(token.encode()).hexdigest(),role,manager_id))
    return token
def redeem(token,name,email,password):
    codehash=hashlib.sha256(token.strip().encode()).hexdigest()
    with connect() as c:
        invite=c.execute("SELECT * FROM invites WHERE code_hash=? AND redeemed_at IS NULL AND expires_at > datetime('now')",(codehash,)).fetchone()
        if not invite: raise ValueError('Invalid or expired invitation')
        c.execute('INSERT INTO users(company_id,name,email,password_hash,role,manager_id) VALUES(?,?,?,?,?,?)',(invite['company_id'],name.strip(),email.strip().lower(),hash_password(password),invite['role'],invite['manager_id']))
        c.execute("UPDATE invites SET redeemed_at=datetime('now') WHERE id=? AND redeemed_at IS NULL",(invite['id'],))
def save_preferences(uid,communication,support,share):
    with connect() as c: c.execute('INSERT INTO preferences(user_id,communication,support,share_with_manager) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET communication=excluded.communication,support=excluded.support,share_with_manager=excluded.share_with_manager',(uid,communication,support,int(share)))
def get_preferences(uid):
    with connect() as c:
        p=c.execute('SELECT * FROM preferences WHERE user_id=?',(uid,)).fetchone()
        return dict(p) if p else {'communication':'','support':'','share_with_manager':0}
def visible_team(cid,manager_id):
    with connect() as c:
        return [dict(r) for r in c.execute('''SELECT u.name,p.communication,p.support FROM users u JOIN preferences p ON p.user_id=u.id WHERE u.company_id=? AND u.manager_id=? AND p.share_with_manager=1''',(cid,manager_id))]
