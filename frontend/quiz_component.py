from __future__ import annotations
from typing import Dict, List, Tuple
import streamlit as st
from backend.components.quiz_generator import QuizGenerator


K_ITEMS="quiz_items"; K_ANS="quiz_answers"; K_SUB="quiz_submitted"; K_SCORE="quiz_score"
K_TRY="quiz_try_modal"; K_GG="quiz_gg_modal"; K_MODE="quiz_view_mode"; K_IDX="quiz_idx"
K_SRC="quiz_source_text"; K_SEED="quiz_seed"; K_WORDS="quiz_words"

def _init():
    st.session_state.setdefault(K_ITEMS, [])
    st.session_state.setdefault(K_ANS, {})
    st.session_state.setdefault(K_SUB, False)
    st.session_state.setdefault(K_SCORE, 0)
    st.session_state.setdefault(K_TRY, False)
    st.session_state.setdefault(K_GG, False)
    st.session_state.setdefault(K_MODE, "all")  
    st.session_state.setdefault(K_IDX, 0)
    st.session_state.setdefault(K_SRC, "")
    st.session_state.setdefault(K_SEED, 42)
    st.session_state.setdefault(K_WORDS, 0)

def _ans_idx(q: Dict) -> int:
    i = q.get("answer_idx", q.get("answer_index", 0))
    try:
        i = int(i)
    except Exception:
        i = 0
    return 0 if i < 0 or i > 3 else i

def _progress(answers: Dict[int,str], total: int) -> Tuple[int, float]:
    answered = sum(1 for k in range(total) if answers.get(k) is not None)
    return answered, (answered/total if total else 0.0)

def header(title_words: int, seed: int, n_questions: int):
    left, right = st.columns([3,2])
    with left:
        st.markdown("## 🧩 Take Quiz & Test Your Understanding")
   

# ---- clears radio selections  ----
def _clear_radio_widgets(total: int):
    for i in range(total):
        st.session_state.pop(f"radio_q_{i}", None)
        st.session_state.pop(f"quiz_q_{i}", None)

def _clear_outcome_flags():
    st.session_state[K_TRY] = False
    st.session_state[K_GG]  = False

# ---- regenerates a quiz from the SAME source in session ----
def _regenerate_from_same_source(quiz_generator: QuizGenerator, n_questions: int):
    passage = (st.session_state.get(K_SRC) or "").strip()
    if not passage:
        st.warning("No source text found. Upload/paste text first.")
        return

    new_seed = int(st.session_state.get(K_SEED, 42)) + 1
    st.session_state[K_SEED] = new_seed
    variant_passage = f"{passage}\n\n[variant:{new_seed}]"

    with st.spinner("Generating a new quiz from the same document…"):
        items = quiz_generator.generate_mcqs_hybrid(
            passage=variant_passage,
            n=int(n_questions),
            seed=int(new_seed)
        )

    if not items:
        st.error("Could not generate a new quiz from the same document. Try again.")
        return

    st.session_state[K_ITEMS] = items
    st.session_state[K_ANS]   = {}
    st.session_state[K_SUB]   = False
    st.session_state[K_SCORE] = 0
    st.session_state[K_IDX]   = 0
    _clear_outcome_flags()
    _clear_radio_widgets(int(n_questions))
    st.toast("New quiz generated from the same PDF/text.", icon="✨")
    st.rerun()

# ---- fake modal ----
_FAKE_MODAL_CSS = """
<style>
.fake-overlay{position:fixed;inset:0;background:rgba(0,0,0,.35);z-index:9999;display:flex;align-items:center;justify-content:center;}
.fake-modal{width:520px;max-width:92vw;background:#fff;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.15);padding:20px 22px;}
.fake-modal h4{margin:0 0 10px 0;}
.fake-msg{background:#fff7d6;border:1px solid #fae6a6;color:#7a5d00;padding:10px 12px;border-radius:10px;margin:10px 0 16px 0;}
.fake-actions{display:flex;gap:12px;}
</style>
"""
def _fake_modal(title:str, body_md:str, left_label:str, right_label:str, close_label:str,
                left_key:str, right_key:str, close_key:str):
    st.markdown(_FAKE_MODAL_CSS, unsafe_allow_html=True)
    st.markdown('<div class="fake-overlay"><div class="fake-modal">', unsafe_allow_html=True)
    st.markdown(f"<h4>{title}</h4>", unsafe_allow_html=True)
    st.markdown(f'<div class="fake-msg">{body_md}</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1: left_clicked  = st.button(left_label,  key=left_key,  use_container_width=True)
    with c2: right_clicked = st.button(right_label, key=right_key, use_container_width=True)
    with c3: close_clicked = st.button(close_label, key=close_key, use_container_width=True)
    st.markdown('</div></div>', unsafe_allow_html=True)
    return left_clicked, right_clicked, close_clicked

def render_quiz(quiz_generator, show_explanations: bool):
    _init()
    items: List[Dict] = st.session_state[K_ITEMS]
    if not items:
        st.info("Generate a quiz to begin.")
        return

    total = len(items)
    answers = st.session_state[K_ANS]
    submitted = st.session_state[K_SUB]
    mode = st.session_state[K_MODE]

    # progress
    answered, pct = _progress(answers, total)
    st.progress(pct, text=f"Answered {answered}/{total}")
    st.caption(f"{int(pct*100)}%")
    st.write("")

    # questions
    if mode == "all":
        for i, q in enumerate(items):
            _one(i, q, submitted, show_explanations)
            st.write("---")
    else:
        i = st.session_state[K_IDX]
        _one(i, items[i], submitted, show_explanations)
        c1, c2, c3 = st.columns([1,1,1])
        with c1:
            if st.button("← Prev", disabled=(i==0)):
                st.session_state[K_IDX]-=1; st.rerun()
        with c2:
            st.caption(f"Question {i+1} / {total}")
        with c3:
            if st.button("Next →", disabled=(i==total-1)):
                st.session_state[K_IDX]+=1; st.rerun()

    # actions
    a1, a2, a3 = st.columns([1,1,1])
    with a1:
        if st.button("✅ Submit", type="primary", disabled=submitted):
            score = sum(1 for i, q in enumerate(items) if answers.get(i) == q["options"][_ans_idx(q)])
            st.session_state[K_SCORE] = int(score)
            st.session_state[K_SUB]   = True
            st.session_state[K_TRY]   = (score <= 5)
            st.session_state[K_GG]    = (score == total)
            st.toast(f"Score: {score}/{total}", icon="✅" if score > 5 else "❗")
            st.rerun() 

    with a2:
        if st.button("↩️ Reset answer options"):
            st.session_state[K_ANS]  = {}
            st.session_state[K_SUB]  = False
            st.session_state[K_SCORE]= 0
            _clear_outcome_flags()
            _clear_radio_widgets(total)
            st.rerun()

    with a3:
        if st.button("✨ Take another quiz"):
            _regenerate_from_same_source(quiz_generator, n_questions=total)

    # source preview
    if st.session_state[K_SRC]:
        with st.expander("📄 Source text used (first ~4000 chars)"):
            st.code(st.session_state[K_SRC][:4000])

    _modals(quiz_generator, total)

def _one(i: int, q: Dict, submitted: bool, show_expl: bool):
    st.markdown(f"**Q{i+1}. {q['question']}**")
    choice = st.radio(
        f"quiz_q_{i}",
        q["options"],
        index=None if not submitted else (
            q["options"].index(st.session_state[K_ANS].get(i))
            if st.session_state[K_ANS].get(i) in q["options"] else None
        ),
        label_visibility="collapsed",
        key=f"radio_q_{i}"
    )
    st.session_state[K_ANS][i] = choice
    if submitted and show_expl:
        correct = q["options"][_ans_idx(q)]
        user = st.session_state[K_ANS].get(i)
        ok = (user == correct)
        st.markdown(("✅ **Correct.** " if ok else "❌ **Incorrect.** ") + f"Correct answer: *{correct}*")
        expl = (q.get("explanation") or "").strip()
        if expl:
            st.caption(expl)

def _modals(quiz_generator: QuizGenerator, total: int):
    score = st.session_state[K_SCORE]

    # ---- TRY AGAIN (score ≤ 5) ----
    if st.session_state.get(K_TRY, False):
        @st.dialog("🔁 Try again?")
        def _try_again_dialog():
            st.warning(f"You scored ≤ 5/10.\n\nScore: **{score}/{total}**")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("🔁 Try Again", key="btn_retry"):
                    # fully reset state 
                    for k in [K_SCORE, K_SUB, K_TRY, K_GG]:
                        st.session_state.pop(k, None)
                    st.session_state[K_IDX] = 0
                    _clear_radio_widgets(total)
                    st.rerun()

            with c2:
                if st.button("✨ New Quiz", key="btn_newquiz"):
                    for k in [K_SCORE, K_SUB, K_TRY, K_GG]:
                        st.session_state.pop(k, None)
                    st.session_state[K_IDX] = 0
                    _clear_radio_widgets(total)
                    _regenerate_from_same_source(quiz_generator, n_questions=total)

        _try_again_dialog() 

    # ---- CONGRATS (perfect score) ----
    if st.session_state.get(K_GG, False):
        @st.dialog("🎉 Congratulations! 🏆")
        def _gg_dialog():
            st.success(f"Perfect score — **{total}/{total}**. Great job!")
            if st.button("✨ New Quiz", key="btn_gg_newquiz"):
                for k in [K_SCORE, K_SUB, K_TRY, K_GG]:
                    st.session_state.pop(k, None)
                st.session_state[K_IDX] = 0
                _clear_radio_widgets(total)
                _regenerate_from_same_source(quiz_generator, n_questions=total)

        _gg_dialog() 
