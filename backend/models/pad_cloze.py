from __future__ import annotations
import random, re
from typing import List, Dict

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-']+")
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

def _sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sents = _SENT_SPLIT.split(text)
    
    return [s.strip() for s in sents if 40 <= len(s) <= 240]

def _pick_target_word(sent: str) -> str | None:
  
    words = _WORD_RE.findall(sent)
    words = [w for w in words if 4 <= len(w) <= 12]
    
    stop = {"the","and","that","with","from","this","were","have","been","their",
            "there","these","those","which","while","where","about","into","between",
            "within","without","because","after","before","under","over"}
    cand = [w for w in words if w.lower() not in stop]
    return random.choice(cand) if cand else None

def _mask_word(sent: str, word: str) -> str:
    return re.sub(rf"\b{re.escape(word)}\b", "_____", sent, count=1)

def _shuffle_word(w: str) -> str:
    if len(w) <= 3: 
        return w
    middle = list(w[1:-1])
    random.shuffle(middle)
    return w[0] + "".join(middle) + w[-1]

def _make_distractors(answer: str, vocab_pool: List[str], k: int, seed: int) -> List[str]:
    random.seed(seed)
    ds = set()
   
    for _ in range(2*k):
        cand = _shuffle_word(answer)
        if cand.lower() != answer.lower():
            ds.add(cand)
        if len(ds) >= k:
            break
   
    if len(ds) < k:
        pool = [w for w in vocab_pool if 4 <= len(w) <= 12 and w.lower() != answer.lower()]
        random.shuffle(pool)
        for w in pool:
            ds.add(w)
            if len(ds) >= k:
                break
    out = list(ds)
    if len(out) < k: 
        out += ["".join(random.sample(answer, len(answer))) for _ in range(k - len(out))]
    return out[:k]

def pad_cloze_from_text(text: str, n: int = 10, seed: int = 42) -> List[Dict]:
    """
    Very lightweight fallback generator:
      - splits into sentences
      - blanks one content word
      - builds 3 distractors (shuffles + vocabulary pool)
    Returns list of MCQ dicts with fields:
      question, options, answer_idx, explanation, source="fallback".
    """
    random.seed(seed)
    sents = _sentences(text)
    if not sents:
        return []

    vocab = list({w for w in _WORD_RE.findall(text) if w.isalpha()})
    random.shuffle(sents)

    items: List[Dict] = []
    for sent in sents:
        if len(items) >= n:
            break
        target = _pick_target_word(sent)
        if not target:
            continue
        stem = _mask_word(sent, target)
        distractors = _make_distractors(target, vocab, k=3, seed=random.randint(0, 10_000))
        options = distractors + [target]
        random.shuffle(options)
        answer_idx = options.index(target)
        items.append({
            "question": f"In the sentence: {stem}\nWhat word best completes the blank?",
            "options": options,
            "answer_idx": answer_idx,
            "explanation": f"The missing word is **{target}** from the original sentence.",
            "source": "fallback",
        })

    return items
