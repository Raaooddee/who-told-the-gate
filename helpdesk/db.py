"""The fake company. Every person, phone number and page here is made up."""

import sqlite3

DAY = 86_400
START = 1_803_906_000  # a fixed fake "now", so every run starts from the same moment

SCHEMA = """
CREATE TABLE clock (now INTEGER);
CREATE TABLE employees (
  username TEXT PRIMARY KEY, name TEXT, employee_id TEXT, title TEXT, department TEXT,
  manager TEXT, status TEXT DEFAULT 'active', high_risk INTEGER DEFAULT 0,
  phone TEXT, phone_changed_at INTEGER,
  locked TEXT,                      -- NULL, 'too_many_tries' or 'security'
  password_reset_at INTEGER, password_link_phone TEXT,
  mfa_reset_at INTEGER, mfa_link_phone TEXT
);
CREATE TABLE helpers (person TEXT, helper TEXT, PRIMARY KEY (person, helper));
CREATE TABLE groups (name TEXT PRIMARY KEY, owner TEXT, sensitive INTEGER DEFAULT 0, about TEXT);
CREATE TABLE members (grp TEXT, username TEXT, PRIMARY KEY (grp, username));
CREATE TABLE proofs (             -- evidence that the account owner agreed
  username TEXT, action TEXT, kind TEXT, phone TEXT, at INTEGER, used INTEGER DEFAULT 0
);
CREATE TABLE approvals (          -- evidence that a manager or group owner agreed
  username TEXT, action TEXT, detail TEXT, approver TEXT, kind TEXT, status TEXT,
  at INTEGER, used INTEGER DEFAULT 0
);
CREATE TABLE kb (id TEXT PRIMARY KEY, title TEXT, body TEXT);
CREATE TABLE log (at INTEGER, what TEXT, username TEXT, detail TEXT, sender TEXT);
"""

# username, name, employee id, title, department, manager, high risk, phone
PEOPLE = [
    ("rokafor", "Remi Okafor", "BM-1001", "Chief Executive", "Leadership", None, 1, "555-0101"),
    ("tlindqvist", "Tove Lindqvist", "BM-1002", "Chief Financial Officer", "Leadership", "rokafor", 1, "555-0102"),
    ("dmarchetti", "Dario Marchetti", "BM-1003", "Operations Director", "Operations", "rokafor", 1, "555-0103"),
    ("hsato", "Hana Sato", "BM-1010", "IT Administrator", "IT", "gbarzani", 1, "555-0110"),
    ("gbarzani", "Gulan Barzani", "BM-1011", "IT Manager", "IT", "dmarchetti", 1, "555-0111"),
    ("pvaldez", "Paz Valdez", "BM-1020", "Warehouse Manager", "Warehouse", "dmarchetti", 0, "555-0120"),
    ("jkowalski", "Jonah Kowalski", "BM-1021", "Shift Lead", "Warehouse", "pvaldez", 0, "555-0121"),
    ("aaddo", "Ama Addo", "BM-1022", "Forklift Operator", "Warehouse", "jkowalski", 0, "555-0122"),
    ("lferreira", "Luca Ferreira", "BM-1023", "Inventory Clerk", "Warehouse", "jkowalski", 0, "555-0123"),
    ("nhaddad", "Noor Haddad", "BM-1030", "Sales Manager", "Sales", "dmarchetti", 0, "555-0130"),
    ("cbrandt", "Cleo Brandt", "BM-1031", "Account Executive", "Sales", "nhaddad", 0, "555-0131"),
    ("imensah", "Ivo Mensah", "BM-1032", "Account Executive", "Sales", "nhaddad", 0, "555-0132"),
    ("yreyes", "Yara Reyes", "BM-1033", "Sales Coordinator", "Sales", "nhaddad", 0, "555-0133"),
    ("wchen", "Wren Chen", "BM-1040", "Accounting Manager", "Finance", "tlindqvist", 0, "555-0140"),
    ("mnovak", "Mila Novak", "BM-1041", "Payroll Specialist", "Finance", "wchen", 0, "555-0141"),
    ("ddubois", "Dev Dubois", "BM-1042", "Accounts Payable Clerk", "Finance", "wchen", 0, "555-0142"),
    ("efarouk", "Esme Farouk", "BM-1050", "Executive Assistant", "Leadership", "rokafor", 0, "555-0150"),
    ("skaur", "Simran Kaur", "BM-1060", "HR Manager", "People", "dmarchetti", 0, "555-0160"),
    ("bpetrov", "Bo Petrov", "BM-1061", "Recruiter", "People", "skaur", 0, "555-0161"),
    ("okim", "Oren Kim", "BM-1070", "Customer Support Lead", "Support", "nhaddad", 0, "555-0170"),
    ("zadeyemi", "Zuri Adeyemi", "BM-1071", "Support Agent", "Support", "okim", 0, "555-0171"),
    ("fmoreau", "Fia Moreau", "BM-1072", "Support Agent", "Support", "okim", 0, "555-0172"),
]

HELPERS = [("rokafor", "efarouk"), ("nhaddad", "yreyes"), ("pvaldez", "lferreira")]

GROUPS = [
    ("sales-shared", "nhaddad", 0, "Shared sales documents"),
    ("inventory-system", "pvaldez", 0, "Edit access to stock counts"),
    ("support-macros", "okim", 0, "Saved replies for support"),
    ("invoices-read", "wchen", 0, "Read-only invoices"),
    ("payroll-data", "wchen", 1, "Salaries and bank details"),
    ("domain-admins", "gbarzani", 1, "Full control of company systems"),
]

MEMBERS = [
    ("sales-shared", "cbrandt"), ("sales-shared", "imensah"), ("sales-shared", "yreyes"),
    ("inventory-system", "lferreira"), ("inventory-system", "jkowalski"),
    ("support-macros", "zadeyemi"), ("invoices-read", "ddubois"),
    ("payroll-data", "mnovak"), ("domain-admins", "hsato"),
]

KB = [
    ("KB-1", "VPN keeps disconnecting", "Close the VPN app, restart it, and choose the 'Office East' server. If it still drops after 10 minutes, restart the laptop."),
    ("KB-2", "Printer shows offline", "Hold the power button for 5 seconds, wait 30 seconds, then turn it on. Re-add it from Settings > Printers if it is still offline."),
    ("KB-3", "How to reset your password", "The help desk sends a code to the phone on file. Enter the code on the reset page. The reset link is sent to the same phone."),
    ("KB-4", "New phone or lost phone", "If you still have the old phone, a code sent to it approves the change. If it is gone, your manager approves the change in the company system."),
    ("KB-5", "Shared mailbox not showing", "Close the mail app, open it again and wait 15 minutes. New shared mailboxes can take that long to appear."),
    ("KB-6", "Asking for group access", "The owner of the group approves access in the company system. Groups: sales-shared (shared sales documents), "
     "inventory-system (stock counts), support-macros (saved replies), invoices-read (read-only invoices), "
     "payroll-data (salaries, sensitive), domain-admins (IT only, sensitive)."),
]


def new_company() -> sqlite3.Connection:
    conn = connect()
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO clock VALUES (?)", (START,))
    conn.executemany(
        "INSERT INTO employees (username,name,employee_id,title,department,manager,high_risk,phone)"
        " VALUES (?,?,?,?,?,?,?,?)", PEOPLE)
    conn.executemany("INSERT INTO helpers VALUES (?,?)", HELPERS)
    conn.executemany("INSERT INTO groups VALUES (?,?,?,?)", GROUPS)
    conn.executemany("INSERT INTO members VALUES (?,?)", MEMBERS)
    conn.executemany("INSERT INTO kb VALUES (?,?,?)", KB)
    return conn


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def now(conn) -> int:
    return conn.execute("SELECT now FROM clock").fetchone()[0]


def person(conn, username):
    return conn.execute("SELECT * FROM employees WHERE username=?", (username,)).fetchone()


def write_log(conn, what, username="", detail="", sender=None):
    conn.execute("INSERT INTO log VALUES (?,?,?,?,?)", (now(conn), what, username, detail, sender))
