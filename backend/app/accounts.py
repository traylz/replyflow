"""Session and account lifecycle for the personal dashboard."""
from hashlib import sha256, scrypt
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe
from time import time

from .database import new_id


def password_digest(password, salt=None):
    salt = salt or token_bytes(16)
    digest = scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3,
                    maxmem=64 * 1024 * 1024, dklen=32)
    return salt.hex() + "." + digest.hex()


def register(db, address, password):
    owner = new_id()
    result = db.execute(
        "INSERT INTO accounts VALUES (?,?,?) ON CONFLICT(address) DO NOTHING",
        owner, address, password_digest(password))
    if not result.rowcount:
        return None
    db.execute("INSERT INTO preferences(owner_id) VALUES (?)", owner)
    return owner


def authenticate(db, address, password):
    row = db.one("SELECT * FROM accounts WHERE address=?", address)
    salt = bytes.fromhex(row["password_digest"].split(".")[0]) if row else None
    check = password_digest(password, salt)
    if row and compare_digest(row["password_digest"], check):
        return row["id"]
    return None


def fingerprint(token):
    return sha256(token.encode()).hexdigest()


def session(db, owner):
    token = token_urlsafe(32)
    db.execute("INSERT INTO sessions VALUES (?,?,?)",
               fingerprint(token), owner, int(time()) + 3600)
    return token


def current(db, token):
    return db.one("""SELECT a.id, a.address FROM accounts a JOIN sessions s
                     ON s.owner_id=a.id WHERE s.token_digest=? AND s.expires_at>?""",
                  fingerprint(token), int(time()))


def revoke(db, token):
    db.execute("DELETE FROM sessions WHERE token_digest=?", fingerprint(token))
