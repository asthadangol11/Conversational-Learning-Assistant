from __future__ import annotations
import os, json, time
from typing import Any, Dict, List

BASE = os.path.join("data", "users")

def _ubase(uid: str) -> str:
    p = os.path.join(BASE, uid); os.makedirs(p, exist_ok=True); return p

def _append_jsonl(path: str, rec: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def log_activity(uid: str, kind: str, payload: Dict[str, Any]) -> None:
    rec = {"ts": time.time(), "kind": kind, **payload}
    _append_jsonl(os.path.join(_ubase(uid), "activity.log.jsonl"), rec)

def save_document(uid: str, file_name: str, metadata: Dict[str, Any], chunks: List[Dict[str, Any]]) -> str:
    doc_id = f"{int(time.time())}-{abs(hash(file_name))%10_000_000}"
    ddir = os.path.join(_ubase(uid), "documents", doc_id); os.makedirs(ddir, exist_ok=True)
    with open(os.path.join(ddir, "meta.json"), "w", encoding="utf-8") as f: json.dump({"file_name": file_name, **metadata}, f, indent=2)
    with open(os.path.join(ddir, "chunks.json"), "w", encoding="utf-8") as f: json.dump(chunks, f, indent=2)
    log_activity(uid, "document_saved", {"doc_id": doc_id, "file_name": file_name})
    return doc_id

def save_summary(uid: str, doc_id: str, summary_text: str, metrics: Dict[str, Any]) -> str:
    out = os.path.join(_ubase(uid), "summaries", f"{doc_id}.json")
    with open(out, "w", encoding="utf-8") as f: json.dump({"summary": summary_text, "metrics": metrics, "ts": time.time()}, f, indent=2)
    log_activity(uid, "summary_created", {"doc_id": doc_id}); return out

def append_chat_turn(uid: str, doc_id: str, question: str, answer: str, sources: List[Dict[str, Any]]) -> None:
    path = os.path.join(_ubase(uid), "chats", f"{doc_id}.jsonl")
    _append_jsonl(path, {"ts": time.time(), "q": question, "a": answer, "sources": sources})
    log_activity(uid, "chat_turn", {"doc_id": doc_id})

def save_quiz_result(uid: str, doc_id: str, items: List[Dict[str, Any]], score: Dict[str, Any]) -> str:
    out = os.path.join(_ubase(uid), "quizzes", f"{doc_id}-{int(time.time())}.json")
    with open(out, "w", encoding="utf-8") as f: json.dump({"items": items, "score": score, "ts": time.time()}, f, indent=2)
    log_activity(uid, "quiz_completed", {"doc_id": doc_id, "score": score}); return out

def list_recent(uid: str, kind: str, limit: int = 10):
    base = os.path.join(_ubase(uid), kind)
    if not os.path.exists(base): return []
    entries = []
    for fn in sorted(os.listdir(base), reverse=True):
        full = os.path.join(base, fn)
        entries.append({"name": fn, "path": full, "ts": os.path.getmtime(full)})
    return entries[:limit]
