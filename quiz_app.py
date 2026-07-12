import os
import pandas as pd
import streamlit as st
from pyngrok import ngrok

st.set_page_config(page_title="Interactive MCQ Quiz", layout="centered")
st.title("🎯 Interactive MCQ Quiz App")

# --- 1. HARDCODED FILE CONFIGURATIONS ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# Main hardcoded questions file configuration (.xlsx)
MAIN_QUESTIONS_FILE = os.path.join(CURRENT_DIR, "my_questions.xlsx")
MISTAKES_FILE = os.path.join(CURRENT_DIR, "my_mistakes.csv")


# --- 2. AUTOMATIC IPHONE TUNNELING (NGROK) ---
# Your personal Ngrok authtoken is now hardcoded here:
NGROK_TOKEN = "3GOPvb5kiG92GfxZ6ulCAoZ0c4H_6skbqy21ETtywGoSrfkUF"

if NGROK_TOKEN != "PASTE_YOUR_NGROK_AUTHTOKEN_HERE":
    try:
        ngrok.set_auth_token(NGROK_TOKEN)
        tunnels = ngrok.get_tunnels()
        if not tunnels:
            public_url = ngrok.connect(8501).public_url
            st.toast("🌐 Public Phone Link Active!", icon="📱")
        else:
            public_url = tunnels[0].public_url

        st.sidebar.success("📱 iPhone Remote Access Link:")
        st.sidebar.code(public_url)
    except Exception as e:
        st.sidebar.error(f"Ngrok Tunnel Error: {e}")


# --- 3. STATE INITIALIZATION ---
if "current_index" not in st.session_state:
    st.session_state.current_index = 0
if "score" not in st.session_state:
    st.session_state.score = 0
if "incorrect_questions" not in st.session_state:
    st.session_state.incorrect_questions = []
if "quiz_started" not in st.session_state:
    st.session_state.quiz_started = False
if "answered" not in st.session_state:
    st.session_state.answered = False
if "feedback" not in st.session_state:
    st.session_state.feedback = ""
if "show_explanation" not in st.session_state:
    st.session_state.show_explanation = False
if "active_quiz_data" not in st.session_state:
    st.session_state.active_quiz_data = None
if "prev_quiz_mode" not in st.session_state:
    st.session_state.prev_quiz_mode = "Practice Hardcoded Main Questions 📚"


def reset_quiz():
    st.session_state.current_index = 0
    st.session_state.score = 0
    st.session_state.incorrect_questions = []
    st.session_state.quiz_started = True
    st.session_state.answered = False
    st.session_state.feedback = ""
    st.session_state.show_explanation = False


# --- 4. SIDEBAR CONTROL PANEL ---
st.sidebar.header("⚙️ Quiz Controls")
quiz_mode = st.sidebar.radio(
    "Choose Quiz Source:",
    [
        "Practice Hardcoded Main Questions 📚",
        "Upload a Custom CSV File 📤",
        "Practice Saved Mistakes File 🔄",
    ],
)

if quiz_mode != st.session_state.prev_quiz_mode:
    st.session_state.quiz_started = False
    st.session_state.active_quiz_data = None
    st.session_state.prev_quiz_mode = quiz_mode

questions = []
ready_to_load = False
required_cols = [
    "Question",
    "Option A",
    "Option B",
    "Option C",
    "Option D",
    "Correct Answer",
]

# Mode 1: Hardcoded Excel Mode
if quiz_mode == "Practice Hardcoded Main Questions 📚":
    if os.path.exists(MAIN_QUESTIONS_FILE):
        try:
            df = pd.read_excel(MAIN_QUESTIONS_FILE)
            if not all(col in df.columns for col in required_cols):
                st.error(
                    f"Your Excel file sheets must contain these column names: {', '.join(required_cols)}"
                )
            else:
                questions = df.to_dict(orient="records")
                st.sidebar.success(f"Loaded {len(questions)} Excel questions!")
                ready_to_load = True
        except Exception as e:
            st.error(f"Error reading hardcoded Excel file: {e}")
    else:
        st.sidebar.error("Hardcoded file `my_questions.xlsx` not found.")
        st.info(
            f"💡 Drop your default Excel file into this location to use it: `{MAIN_QUESTIONS_FILE}`"
        )

# Mode 2: Manual Upload Mode
elif quiz_mode == "Upload a Custom CSV File 📤":
    uploaded_file = st.sidebar.file_uploader(
        "Upload your MCQ CSV file", type=["csv"], key="main_quiz_uploader"
    )
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        if not all(col in df.columns for col in required_cols):
            st.error(
                f"Uploaded CSV must contain: {', '.join(required_cols)}"
            )
        else:
            questions = df.to_dict(orient="records")
            st.sidebar.success(f"Successfully processed {len(questions)} items!")
            ready_to_load = True
    else:
        st.info("💡 Drag and drop your custom quiz sheet here to start.")

# Mode 3: Mistakes Mode
elif quiz_mode == "Practice Saved Mistakes File 🔄":
    if os.path.exists(MISTAKES_FILE) and os.path.getsize(MISTAKES_FILE) > 0:
        try:
            mistakes_df = pd.read_csv(MISTAKES_FILE)
            if all(col in mistakes_df.columns for col in required_cols):
                questions = mistakes_df.to_dict(orient="records")
                st.sidebar.success(f"Loaded {len(questions)} tracked mistakes!")
                ready_to_load = True
            else:
                st.sidebar.error("The saved mistakes file layout does not match.")
        except Exception:
            st.sidebar.error("⚠️ Saved mistakes database file is corrupted.")
    else:
        st.sidebar.warning("No tracking history found yet!")


# --- 5. LOG TRACKER LOGIC ---
def update_mistakes_log(current_q, is_correct, options_map, true_correct_text):
    mistake_entry = {
        "Question": current_q["Question"],
        "Option A": options_map["A"],
        "Option B": options_map["B"],
        "Option C": options_map["C"],
        "Option D": options_map["D"],
        "Correct Answer": true_correct_text,
        "Explanation": current_q.get("Explanation", "No explanation provided."),
        "Total Attempts": 1,
        "Correct Count": 1 if is_correct else 0,
    }

    if not os.path.exists(MISTAKES_FILE):
        pd.DataFrame([mistake_entry]).to_csv(MISTAKES_FILE, index=False)
    else:
        try:
            existing_m = pd.read_csv(MISTAKES_FILE)
            if "Total Attempts" not in existing_m.columns:
                existing_m["Total Attempts"] = 1
            if "Correct Count" not in existing_m.columns:
                existing_m["Correct Count"] = 0

            match_mask = existing_m["Question"] == current_q["Question"]
            if match_mask.any():
                idx = existing_m.index[match_mask][0]
                existing_m.at[idx, "Total Attempts"] += 1
                if is_correct:
                    existing_m.at[idx, "Correct Count"] += 1
            else:
                new_row = pd.DataFrame([mistake_entry])
                existing_m = pd.concat([existing_m, new_row], ignore_index=True)

            existing_m.to_csv(MISTAKES_FILE, index=False)
        except Exception:
            pd.DataFrame([mistake_entry]).to_csv(MISTAKES_FILE, index=False)


# --- 6. MAIN QUIZ ENGINE ---
if ready_to_load and len(questions) > 0:
    if not st.session_state.quiz_started:
        st.info(f"📋 Ready with {len(questions)} items. Click below to initiate.")
        if st.button("🚀 Start Session", use_container_width=True):
            reset_quiz()
            st.session_state.active_quiz_data = questions
            st.rerun()

    if st.session_state.quiz_started and st.session_state.active_quiz_data is not None:
        active_qs = st.session_state.active_quiz_data
        idx = st.session_state.current_index

        if idx < len(active_qs):
            current_q = active_qs[idx]
            st.subheader(f"Question {idx + 1} of {len(active_qs)}")
            st.write(f"### {current_q['Question']}")

            options_map = {
                "A": str(current_q.get("Option A", "")).strip(),
                "B": str(current_q.get("Option B", "")).strip(),
                "C": str(current_q.get("Option C", "")).strip(),
                "D": str(current_q.get("Option D", "")).strip(),
            }

            raw_correct = str(current_q["Correct Answer"]).strip()
            if raw_correct.upper() in options_map:
                true_correct_text = options_map[raw_correct.upper()]
            else:
                true_correct_text = raw_correct

            for letter, option_text in options_map.items():
                if st.button(
                    option_text, key=f"q_{idx}_{letter}", use_container_width=True
                ):
                    if not st.session_state.answered:
                        st.session_state.answered = True

                        if option_text.lower() == true_correct_text.lower():
                            st.session_state.score += 1
                            st.session_state.feedback = "✅ Correct!"
                            update_mistakes_log(
                                current_q,
                                True,
                                options_map,
                                true_correct_text,
                            )
                        else:
                            st.session_state.feedback = f"❌ Incorrect. The correct answer was: **{true_correct_text}**"
                            update_mistakes_log(
                                current_q,
                                False,
                                options_map,
                                true_correct_text,
                            )
                        st.rerun()

            if st.session_state.answered:
                st.info(st.session_state.feedback)
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("💡 Show Explanation", use_container_width=True):
                        st.session_state.show_explanation = True
                with col2:
                    if st.button("Next Question ➡️", use_container_width=True):
                        st.session_state.current_index += 1
                        st.session_state.answered = False
                        st.session_state.feedback = ""
                        st.session_state.show_explanation = False
                        st.rerun()

                if st.session_state.show_explanation:
                    st.markdown("---")
                    st.write("### 📖 Explanation:")
                    st.write(
                        current_q.get(
                            "Explanation",
                            "No explanation provided for this question.",
                        )
                    )

        else:
            st.success("🎉 Session Finished!")
            st.metric(
                label="Final Score",
                value=f"{st.session_state.score} / {len(active_qs)}",
            )
            if st.button("🔄 Restart Set"):
                reset_quiz()
                st.rerun()

        # --- 7. SUMMARY REPORTING TABLE ---
        st.markdown("---")
        st.subheader("📁 Permanent Mistakes Log Summary")
        if os.path.exists(MISTAKES_FILE) and os.path.getsize(MISTAKES_FILE) > 0:
            try:
                saved_mistakes_df = pd.read_csv(MISTAKES_FILE)
                if "Total Attempts" not in saved_mistakes_df.columns:
                    saved_mistakes_df["Total Attempts"] = 1
                if "Correct Count" not in saved_mistakes_df.columns:
                    saved_mistakes_df["Correct Count"] = 0

                st.warning(
                    f"Total questions tracked in history file: {len(saved_mistakes_df)}"
                )
                display_df = saved_mistakes_df[
                    ["Question", "Total Attempts", "Correct Count", "Correct Answer"]
                ]
                st.dataframe(display_df, use_container_width=True)
            except Exception:
                st.error("⚠️ Old file structure conflict detected.")

            if os.path.exists(MISTAKES_FILE) and st.button(
                "🗑️ Reset Master Mistakes History File"
            ):
                os.remove(MISTAKES_FILE)
                st.session_state.incorrect_questions = []
                st.success("History log reset safely!")
                st.rerun()