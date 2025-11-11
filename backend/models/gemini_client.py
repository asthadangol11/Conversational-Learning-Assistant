from __future__ import annotations
import json, os, re, requests
from typing import List, Dict


GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")



def _strip_code_fence(txt: str) -> str:
    txt = (txt or "").strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```[a-zA-Z]*\n", "", txt)
        txt = re.sub(r"\n```$", "", txt)
    return txt.strip()

def _try_json_load(s: str):
    try:
        return json.loads(s)
    except Exception:
        return None

def _salvage_partial_array(txt: str) -> List[Dict]:
    """
    Be forgiving when the model gets cut off mid-array.
    We try to extract from the first '[' to the last complete '}' and form a valid JSON array.
    Also removes a trailing comma if present before the last object.
    """
    if not txt:
        return []
   
    a = txt.find("[")
    if a == -1:
        return []
   
    z = txt.rfind("}")
    if z == -1 or z <= a:
        return []
    candidate = txt[a : z + 1]

    
    candidate = re.sub(r",\s*\}$", "}", candidate)

    
    if not candidate.strip().startswith("["):
        candidate = "[" + candidate
    if not candidate.strip().endswith("]"):
        candidate = candidate + "]"

    data = _try_json_load(candidate)
    if isinstance(data, list):
       
        return [x for x in data if isinstance(x, dict)]
    return []

def _coerce_json(txt: str) -> List[Dict]:
    """
    Robustly parse a JSON array of MCQs from model text.
    Tries: direct load -> extract [...] -> salvage partial.
    """
    txt = _strip_code_fence(txt)

    if txt.startswith("[") and txt.rstrip().endswith("]"):
        data = _try_json_load(txt)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]

    
    m = re.search(r"\[[\s\S]*\]", txt)
    if m:
        data = _try_json_load(m.group(0))
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]

    
    return _salvage_partial_array(txt)

def _normalize(items: List[Dict]) -> List[Dict]:
    out = []
    for q in items or []:
        if not isinstance(q, dict): 
            continue
        opts = q.get("options") or []
        if not (isinstance(opts, list) and len(opts) == 4):
            continue
        ans = q.get("answer_idx")
        if not isinstance(ans, int) or not (0 <= ans < 4):
            continue
        out.append({
            "question": (q.get("question") or "").strip(),
            "options": [str(o).strip() for o in opts],
            "answer_idx": ans,
            "explanation": (q.get("explanation") or "").strip(),
            "source": "gemini",
        })
    return out

# ---------------- API call ----------------

def generate_mcqs_gemini(passage: str, n: int, api_key: str) -> List[Dict]:
    """
    Call Gemini (v1beta) and request JSON directly.
    Returns a normalized list of MCQs or [] on failure.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={api_key}"

    system_instruction = (
        "You create high-quality multiple-choice questions grounded ONLY in the provided passage."
    )
    blueprint = (
        "Create exactly {n} MCQs covering: (1) definition recall, (2) concept understanding, (3) simple application. "
        "Each item MUST be concise: <= 28 words question, options <= 6 words each, explanation <= 18 words. "
        "Each item MUST have EXACTLY 4 options and EXACTLY one correct answer. "
        "Return ONLY a JSON array, nothing else."
    ).format(n=n)

    user_prompt = (
        f"{blueprint}\n\n"
        'JSON schema example:\n'
        '[{"question":"...","options":["A","B","C","D"],"answer_idx":1,"explanation":"..."}]\n\n'
        "PASSAGE:\n" + (passage or "").strip()
    )

    payload = {
        
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generation_config": {
            "temperature": 0.45,
            "max_output_tokens": 2048,          
            "response_mime_type": "application/json",
        },
    }

    try:
        r = requests.post(url, json=payload, timeout=60)
        print("[gemini] HTTP", r.status_code)
        if r.status_code != 200:
            print("[gemini] RAW head:", r.text[:400])
        r.raise_for_status()
        data = r.json()
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        if not parts:
            print("[gemini] No parts returned")
            return []

        raw = parts[0].get("text") or json.dumps(parts[0].get("json", "")) or ""
        items = _coerce_json(raw)
        normalized = _normalize(items)
        if not normalized:
            print("[gemini] JSON parse yielded 0 items. Raw snippet:", (raw or "")[:400])
        return normalized

    except requests.HTTPError as e:
        print("[gemini] HTTP error:", getattr(e.response, "text", str(e)))
        return []
    except Exception as e:
        print("[gemini] Exception:", repr(e))
        return []
