from __future__ import annotations
import json, os, time, hashlib, hmac, secrets
from dataclasses import dataclass, asdict
from typing import Optional, Dict

DATA_DIR = os.path.join("data")
USERS_DB = os.path.join(DATA_DIR, "users.json")
os.makedirs(DATA_DIR, exist_ok=True)

def _load_db() -> Dict[str, dict]:
    if not os.path.exists(USERS_DB): return {}
    with open(USERS_DB, "r", encoding="utf-8") as f: return json.load(f)

def _save_db(db: Dict[str, dict]) -> None:
    tmp = USERS_DB + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(db, f, indent=2, ensure_ascii=False)
    os.replace(tmp, USERS_DB)

def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000)
    return f"pbkdf2:sha256:{salt}:{dk.hex()}"

def _verify_password(password: str, stored: str) -> bool:
    try:
        _, _, salt, hexhash = stored.split(":")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()
        return hmac.compare_digest(candidate, hexhash)
    except Exception:
        return False

@dataclass
class User:
    user_id: str
    name: str
    email: str
    password_hash: str
    created_at: float
    updated_at: float

def find_user_by_email(email: str) -> Optional[User]:
    db = _load_db()
    for rec in db.values():
        if rec.get("email") == email.strip().lower():
            return User(**rec)
    return None

def get_user(user_id: str) -> Optional[User]:
    rec = _load_db().get(user_id)
    return User(**rec) if rec else None

def register_user(name: str, email: str, password: str) -> User:
    if find_user_by_email(email): raise ValueError("Email already registered.")
    user_id = secrets.token_hex(8); now = time.time()
    u = User(user_id, name.strip(), email.strip().lower(), _hash_password(password), now, now)
    db = _load_db(); db[user_id] = asdict(u); _save_db(db)
    _ensure_user_dirs(user_id)
    return u

def authenticate(email: str, password: str) -> Optional[User]:
    u = find_user_by_email(email)
    return u if (u and _verify_password(password, u.password_hash)) else None

def update_profile(user_id: str, name: Optional[str] = None, email: Optional[str] = None) -> User:
    db = _load_db(); rec = db.get(user_id)
    if not rec: raise ValueError("User not found.")
    if name: rec["name"] = name.strip()
    if email: rec["email"] = email.strip().lower()
    rec["updated_at"] = time.time(); db[user_id] = rec; _save_db(db)
    return User(**rec)

def _ensure_user_dirs(user_id: str) -> None:
    base = os.path.join(DATA_DIR, "users", user_id)
    for sub in ["documents", "summaries", "chats", "quizzes"]:
        os.makedirs(os.path.join(base, sub), exist_ok=True)
