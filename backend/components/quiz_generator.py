from __future__ import annotations
import os
import random
from typing import List, Dict, Optional
from backend.models.gemini_client import generate_mcqs_gemini
from backend.models.pad_cloze import pad_cloze_from_text

class QuizGenerator:
    def __init__(
        self,
        api_key: Optional[str] = None,
        target_chunk_len: int = 2800,
        chunk_overlap: int = 200,
        max_questions_per_chunk: int = 4
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.target_chunk_len = target_chunk_len
        self.chunk_overlap = chunk_overlap
        self.max_questions_per_chunk = max_questions_per_chunk

    def _dedupe_keep_order(self, items: List[Dict]) -> List[Dict]:
        """Remove duplicate questions while preserving order."""
        seen = set()
        out = []
        for q in items:
            key = (q.get("question", ""), tuple(q.get("options", [])))
            if key in seen:
                continue
            seen.add(key)
            out.append(q)
        return out

    def _chunk_text(self, passage: str) -> List[str]:
        """Split long text into overlapping chunks."""
        s = (passage or "").strip()
        if len(s) <= self.target_chunk_len:
            return [s] if s else []
        out, i = [], 0
        while i < len(s):
            j = min(len(s), i + self.target_chunk_len)
            out.append(s[i:j])
            if j == len(s):
                break
            i = max(0, j - self.chunk_overlap)
        return out

    def generate_mcqs_hybrid(self, passage: str, n: int, seed: int = 42) -> List[Dict]:
        """
        Generate multiple-choice questions from a passage.
        Uses Gemini first, then falls back to a local cloze generator.
        """
        n = int(n)
        collected: List[Dict] = []

        # If no API key → fallback immediately
        if not self.api_key:
            return pad_cloze_from_text(passage or "", n=n, seed=seed)

        # Gemini-based generation
        for part in self._chunk_text(passage or ""):
            need = n - len(collected)
            if need <= 0:
                break
            ask = min(self.max_questions_per_chunk, need)
            try:
                items = generate_mcqs_gemini(part, ask, self.api_key)
            except Exception:
                items = []
            collected.extend(items or [])
            collected = self._dedupe_keep_order(collected)[:n]

        # Fallback padding if needed
        if len(collected) < n:
            rng = random.Random(seed)
            pads = pad_cloze_from_text(
                passage or "",
                n=n - len(collected),
                seed=rng.randint(0, 10_000)
            )
            collected.extend(pads)

        return collected[:n]
