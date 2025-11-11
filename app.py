import streamlit as st
from backend.auth import authenticate, register_user
from backend.azure.search_index_utils import create_pdf_chunks_index
from backend.azure.azure_client import AZURE_SEARCH_INDEX


st.set_page_config(page_title="Learning Assistant", page_icon="🎓", layout="wide")

# Session bootstrap
if "user" not in st.session_state:
    st.session_state.user = None

left, right = st.columns([6, 2])
with left:
    st.title("📚 Learning Assistant")

with right:
    if st.session_state.user:
        name = st.session_state.user.get("name") or "Signed in"
        c1, c2 = st.columns([2, 1])
        with c1:
            st.caption(f"👤 {name}")
        with c2:
            if st.button("Logout"):
                st.session_state.user = None
                st.success("Signed out.")
                st.rerun()
    else:
        if hasattr(st, "popover"):
            pop = st.popover("Sign in / Register", use_container_width=True)
            with pop:
                tabs = st.tabs(["Login", "Register"])
                # Login tab
                with tabs[0]:
                    with st.form("login_form", clear_on_submit=False):
                        email = st.text_input("Email", key="login_email")
                        password = st.text_input("Password", type="password", key="login_pw")
                        submitted = st.form_submit_button("Login")
                    if submitted:
                        u = authenticate(email, password)
                        if u:
                            st.session_state.user = {"user_id": u.user_id, "name": u.name, "email": u.email}
                            st.success(f"Welcome back, {u.name}!")
                            st.rerun()
                        else:
                            st.error("Invalid email or password.")
                # Register tab
                with tabs[1]:
                    with st.form("register_form", clear_on_submit=False):
                        name_r = st.text_input("Full name", key="reg_name")
                        email_r = st.text_input("Email", key="reg_email")
                        pw1 = st.text_input("Password", type="password", key="reg_pw1")
                        pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
                        submitted_r = st.form_submit_button("Create account")
                    if submitted_r:
                        if not name_r or not email_r or not pw1:
                            st.warning("Please fill all fields.")
                        elif pw1 != pw2:
                            st.error("Passwords do not match.")
                        else:
                            try:
                                register_user(name_r, email_r, pw1)
                                st.success("Account created. You can log in now.")
                            except ValueError as e:
                                st.error(str(e))
        else:
            # Fallback for older Streamlit: inline expander
            with st.expander("Sign in / Register", expanded=False):
                tabs = st.tabs(["Login", "Register"])
                # Login tab
                with tabs[0]:
                    with st.form("login_form", clear_on_submit=False):
                        email = st.text_input("Email", key="login_email")
                        password = st.text_input("Password", type="password", key="login_pw")
                        submitted = st.form_submit_button("Login")
                    if submitted:
                        u = authenticate(email, password)
                        if u:
                            st.session_state.user = {"user_id": u.user_id, "name": u.name, "email": u.email}
                            st.success(f"Welcome back, {u.name}!")
                            st.rerun()
                        else:
                            st.error("Invalid email or password.")
                # Register tab
                with tabs[1]:
                    with st.form("register_form", clear_on_submit=False):
                        name_r = st.text_input("Full name", key="reg_name")
                        email_r = st.text_input("Email", key="reg_email")
                        pw1 = st.text_input("Password", type="password", key="reg_pw1")
                        pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
                        submitted_r = st.form_submit_button("Create account")
                    if submitted_r:
                        if not name_r or not email_r or not pw1:
                            st.warning("Please fill all fields.")
                        elif pw1 != pw2:
                            st.error("Passwords do not match.")
                        else:
                            try:
                                register_user(name_r, email_r, pw1)
                                st.success("Account created. You can log in now.")
                            except ValueError as e:
                                st.error(str(e))


create_pdf_chunks_index(AZURE_SEARCH_INDEX)

st.markdown("### Welcome to the Conversational Learning Tutor 🎓")
st.write(
    "Studying should not feel like juggling five tabs and a stopwatch. Bring your lecture PDF here and follow a calm, sensible "
    "rhythm: **skim the summary**, **ask what you are curious about**, and **practise** with a short quiz—without leaving "
    "the page. Everything is designed to keep you moving, not second-guessing."
)

st.markdown("**What you will do (and why it feels good):**")
st.write(
    "- **Start with clarity.** Get a clean, readable summary so you can see the shape of the material in seconds.\n"
    "- **Ask naturally.** Type questions the way you would say them; we will point you back to the right section so you can trust the answer.\n"
    "- **Check your learming.** Try a quick set of questions with brief explanations—useful, not overwhelming.\n"
    "- **Take tiny breaks.** Need a reset? Pop over to a mini-game for two minutes and return with a clearer head."
)

st.markdown("**A smooth study loop**")
st.write(
    "Upload once, then move through **Summary → Q&A → Quiz** at your own pace. No extra tabs, no drama. "
    "If you’re revisiting a reading, pick up where you left off; your work is right where you expect it."
)

st.markdown("**Made to be kind to your attention**")
st.write(
    "The interface stays quiet and helpful: plain language, friendly prompts, and options that respect your time. "
)

st.markdown("**Ready to begin?**")
st.write(
    "Upload your PDF to **Summaries**, ask a couple of **Q&A** follow-ups, then try a **Quiz** to check your understanding. "
    "That’s it—simple, steady, and surprisingly effective."
)

