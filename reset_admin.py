"""Emergency admin reset. Run in a console from this folder:
    python reset_admin.py NewPassword
Re-enables the 'manager' account, makes it an admin again and sets the password."""
import os, sqlite3, sys
from werkzeug.security import generate_password_hash
if len(sys.argv) < 2 or len(sys.argv[1]) < 6:
    sys.exit("Usage: python reset_admin.py NewPassword   (6 or more characters)")
c = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mahakal_mis.db"))
if "active" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]:
    c.execute("ALTER TABLE users ADD COLUMN active INTEGER DEFAULT 1")
h = generate_password_hash(sys.argv[1].strip())
if c.execute("SELECT 1 FROM users WHERE username='manager'").fetchone():
    c.execute("UPDATE users SET pw=?, role='manager', active=1 WHERE username='manager'", (h,))
else:
    c.execute("INSERT INTO users(username,pw,role,name,active) VALUES('manager',?,'manager','Admin (Managing Director)',1)", (h,))
c.execute("INSERT INTO audit(user,action,detail) VALUES('console','ADMIN_RESET','manager password reset from console')")
c.commit(); print("Done. Log in as 'manager' with the new password.")
