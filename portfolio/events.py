"""JWT-protected event service; SQLite local demo storage."""
import hashlib, hmac, os, secrets, sqlite3, time
import jwt

def hash_password(password, salt=None):
    salt=salt or secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),200000).hex()
    return salt+":"+digest

class Events:
    def __init__(self, path=None):
        self.path=path or os.getenv("PORTFOLIO_DB","portfolio.db")
        self.secret=os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, title TEXT NOT NULL, date TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS registrations (username TEXT, event_id INTEGER, PRIMARY KEY(username,event_id), FOREIGN KEY(event_id) REFERENCES events(id))")
            for name,role in [("admin","admin"),("member","member")]:
                db.execute("INSERT OR IGNORE INTO users VALUES (?,?,?)",(name,hash_password("DemoPass123!"),role))
            db.execute("INSERT OR IGNORE INTO events VALUES (1,?,?)",("AI Automation Workshop","2027-01-15"))
    def connect(self):
        db=sqlite3.connect(self.path); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON");return db
    def login(self, username,password):
        with self.connect() as db: row=db.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
        if not row or not hmac.compare_digest(row["password"],hash_password(password,row["password"].split(":")[0])):
            raise PermissionError("Invalid credentials")
        return jwt.encode({"sub":username,"role":row["role"],"exp":int(time.time())+3600},self.secret,algorithm="HS256")
    def identity(self,token):
        try:
            return jwt.decode(token,self.secret,algorithms=["HS256"],options={"require":["exp","sub","role"]})
        except jwt.InvalidTokenError: raise PermissionError("Invalid or expired token") from None
    def list(self, token):
        user=self.identity(token)
        with self.connect() as db:
            rows=db.execute("SELECT e.*, EXISTS(SELECT 1 FROM registrations r WHERE r.event_id=e.id AND r.username=?) AS registered FROM events e ORDER BY e.id",(user["sub"],)).fetchall()
            return [dict(r) for r in rows]
    def add(self, token, title,date):
        if self.identity(token)["role"]!="admin": raise PermissionError("Admin access required")
        with self.connect() as db:
            cursor=db.execute("INSERT INTO events(title,date) VALUES (?,?)",(title,date)); return cursor.lastrowid
    def register(self, token,event_id):
        user=self.identity(token)
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM events WHERE id=?",(event_id,)).fetchone(): raise ValueError("Event not found")
            db.execute("INSERT OR IGNORE INTO registrations VALUES (?,?)",(user["sub"],event_id))
