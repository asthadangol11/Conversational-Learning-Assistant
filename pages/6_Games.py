import streamlit as st
import random

st.set_page_config(page_title="Games", page_icon="🎮", layout="centered")

st.title("Study Break - Games 🎮")

# Login Guard
u = st.session_state.get("user")
if not u:
    st.warning("Please sign in to play.")
    st.stop()


# Game Selection
GAMES = [
    "Tic Tac Toe",
    "Hangman",
]

game = st.radio("Choose a game:", GAMES, index=0, horizontal=True)

# Tic-tac-toe
WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # cols
    (0, 4, 8), (2, 4, 6)              # diags
]

def ttt_state_key():
    return "games_ttt"

def ttt_score_key():
    return "games_ttt_score"

def ttt_init_game():
    st.session_state[ttt_state_key()] = {
        "board": [""] * 9,   # 0..8
        "turn": "X",         # X=user, O=computer
        "winner": None,
        "game_over": False,
    }

def ttt_init_score():
    st.session_state[ttt_score_key()] = {"wins": 0, "losses": 0, "draws": 0}

def ttt_available(board):
    return [i for i, v in enumerate(board) if v == ""]

def ttt_try(board, idx, sym):
    b = board.copy()
    b[idx] = sym
    return b

def ttt_check_winner(board):
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(cell != "" for cell in board):
        return "draw"
    return None

def ttt_find_winning_move(board, sym):
    for i in ttt_available(board):
        if ttt_check_winner(ttt_try(board, i, sym)) == sym:
            return i
    return None

def ttt_computer_move():
    """Win > block > center > corner > side."""
    s = st.session_state[ttt_state_key()]
    board = s["board"]

    # Win
    win_idx = ttt_find_winning_move(board, "O")
    if win_idx is not None:
        board[win_idx] = "O"; return

    # Block
    block_idx = ttt_find_winning_move(board, "X")
    if block_idx is not None:
        board[block_idx] = "O"; return

    # Center
    if board[4] == "":
        board[4] = "O"; return

    # Corners
    for i in (0, 2, 6, 8):
        if board[i] == "":
            board[i] = "O"; return

    # Sides
    for i in (1, 3, 5, 7):
        if board[i] == "":
            board[i] = "O"; return

def ttt_end_game(result):
    s = st.session_state[ttt_state_key()]
    score = st.session_state[ttt_score_key()]
    s["game_over"] = True
    if result == "X":
        s["winner"] = "You win! 🎉"
        score["wins"] += 1
    elif result == "O":
        s["winner"] = "Computer wins. 🤖"
        score["losses"] += 1
    else:
        s["winner"] = "It's a draw. 🤝"
        score["draws"] += 1

def ttt_handle_user_move(idx):
    s = st.session_state[ttt_state_key()]
    if s["game_over"] or s["board"][idx] != "" or s["turn"] != "X":
        return

    # User move
    s["board"][idx] = "X"
    winner = ttt_check_winner(s["board"])
    if winner:
        ttt_end_game(winner); return

    # Computer move
    s["turn"] = "O"
    ttt_computer_move()
    winner = ttt_check_winner(s["board"])
    if winner:
        ttt_end_game(winner); return

    s["turn"] = "X"

def render_tic_tac_toe():
    # Bootstrap
    if ttt_state_key() not in st.session_state:
        ttt_init_game()
    if ttt_score_key() not in st.session_state:
        ttt_init_score()

    score = st.session_state[ttt_score_key()]
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Wins", score["wins"])
    with c2: st.metric("Losses", score["losses"])
    with c3: st.metric("Draws", score["draws"])
    with c4:
        if st.button("🔁 New Game", use_container_width=True):
            ttt_init_game(); st.rerun()

    with st.expander("Reset options"):
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Reset Scoreboard"):
                ttt_init_score(); st.success("Scoreboard reset.")
        with col_b:
            if st.button("Reset Board"):
                ttt_init_game(); st.success("Board reset.")

    st.divider()

    s = st.session_state[ttt_state_key()]
    board = s["board"]

    status = "Your turn (X)" if not s["game_over"] and s["turn"] == "X" else (
             "Computer thinking…" if not s["game_over"] else s["winner"])
    st.subheader(status)

    for r in range(3):
        cols = st.columns(3, gap="small")
        for c in range(3):
            i = r * 3 + c
            label = board[i] if board[i] else " "
            if cols[c].button(label, key=f"ttt_cell_{i}", use_container_width=True):
                ttt_handle_user_move(i)

    if s["game_over"]:
        if s["winner"].startswith("You win"):
            st.success(s["winner"])
        elif s["winner"].startswith("Computer wins"):
            st.error(s["winner"])
        else:
            st.info(s["winner"])


# Hangman
def hang_key():
    return "games_hangman"

def hang_init():
    WORDS = [
        "vector", "token", "context", "summary", "retrieval", "embedding", "ranking",
        "dataset", "pipeline", "feature", "teacher", "student", "learning", "eval",
        "notebook", "cluster", "storage", "compute", "library", "adapter", "triple",
        "maximum", "assignment", "assessment", "weekend"
    ]
    word = random.choice(WORDS).upper()
    st.session_state[hang_key()] = {
        "word": word,
        "guessed": set(),      # correct letters
        "wrong": set(),        # wrong letters
        "max_wrong": 6,
        "game_over": False,
        "win": False,
    }

def hang_guess(letter: str):
    s = st.session_state[hang_key()]
    if s["game_over"]:
        return
    letter = letter.upper()
    if letter in s["guessed"] or letter in s["wrong"]:
        return
    if letter in s["word"]:
        s["guessed"].add(letter)
    else:
        s["wrong"].add(letter)

    # Check win/lose
    if set(s["word"]) - set(" ") <= s["guessed"]:
        s["game_over"] = True
        s["win"] = True
    elif len(s["wrong"]) >= s["max_wrong"]:
        s["game_over"] = True
        s["win"] = False

def hang_display_word():
    s = st.session_state[hang_key()]
    return " ".join([c if c in s["guessed"] else "_" for c in s["word"]])

HANG_PICS = [
    """
     +---+
     |   |
         |
         |
         |
         |
    =========""",
    """
     +---+
     |   |
     O   |
         |
         |
         |
    =========""",
    """
     +---+
     |   |
     O   |
     |   |
         |
         |
    =========""",
    """
     +---+
     |   |
     O   |
    /|   |
         |
         |
    =========""",
    """
     +---+
     |   |
     O   |
    /|\\  |
         |
         |
    =========""",
    """
     +---+
     |   |
     O   |
    /|\\  |
    /    |
         |
    =========""",
    """
     +---+
     |   |
     O   |
    /|\\  |
    / \\  |
         |
    =========""",
]

def render_hangman():
    if hang_key() not in st.session_state:
        hang_init()

    s = st.session_state[hang_key()]

    cols = st.columns([2, 1])
    with cols[0]:
        stage = min(len(s["wrong"]), s["max_wrong"])
        pic = HANG_PICS[stage]
        st.code(pic, language=None)
    with cols[1]:
        st.metric("Wrong guesses", f"{len(s['wrong'])}/{s['max_wrong']}")
        st.write("Wrong letters: " + ("—" if not s["wrong"] else ", ".join(sorted(s["wrong"]))))

    st.subheader(hang_display_word())

    # Keyboard
    rows = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
    for row in rows:
        row_cols = st.columns(len(row))
        for i, ch in enumerate(row):
            disabled = ch in s["guessed"] or ch in s["wrong"] or s["game_over"]
            if row_cols[i].button(ch, key=f"hang_{ch}", disabled=disabled):
                hang_guess(ch)
                st.rerun()

    bottom = st.columns(3)
    with bottom[0]:
        if st.button("New Word"):
            hang_init(); st.rerun()
    with bottom[1]:
        if st.button("Reveal"):
            s["game_over"] = True; s["win"] = False; st.rerun()
    #with bottom[2]:
       # if st.button("Reset Game"):
           # hang_init(); st.success("Game reset.")

    if s["game_over"]:
        if s["win"]:
            st.success("🎉 You guessed it!")
        else:
            st.error(f"Game over. The word was **{s['word']}**.")


# Router
if game == "Tic Tac Toe":
    render_tic_tac_toe()
elif game == "Hangman":
    render_hangman()

