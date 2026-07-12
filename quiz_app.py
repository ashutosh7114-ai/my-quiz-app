import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Interactive MCQ Quiz", layout="centered")
st.title("🎯 Interactive MCQ Quiz App")

# --- 1. CLOUD FILE CONFIGURATIONS ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_QUESTIONS_FILE = os.path.join(CURRENT_DIR, "my_questions.xlsx")

# --- 2. STATE INITIALIZATION ---
if "current_index" not in st.session_state:
    st.session_state.current_index = 0
if "score" not in st.session_state:
    st.session_state.score = 0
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

def reset_quiz():
    st.session_state.current_index = 0
    st.session_state.score = 0
    st.session_state.quiz_started = True
    st.session_state.answered = False
    st.session_state.feedback = ""
    st.session_state.show_explanation = False

# --- 3. SIDEBAR CONTROL PANEL ---
st.sidebar.header("⚙️ Quiz Controls")
quiz_mode = st.sidebar.radio(
    "Choose Quiz Source:",
    ["Practice Hardcoded Main Questions 📚", "Upload a Custom CSV File 📤"]
)

questions = []
ready_to_load = False
required_cols = ["Question", "Option A", "Option B", "Option C", "Option D", "Correct Answer"]

if quiz_mode == "Practice Hardcoded Main Questions 📚":
    if os.path.exists(MAIN_QUESTIONS_FILE):
        try:
            df = pd.read_excel(MAIN_QUESTIONS_FILE)
            if not all(col in df.columns for col in required_cols):
                st.error(f"Your Excel columns must match: {', '.join(required_cols)}")
            else:
                questions = df.to_dict(orient="records")
                st.sidebar.success(f"Loaded {len(questions)} Excel questions!")
                ready_to_load = True
        except Exception as e:
            st.error(f"Error reading Excel file: {e}")
    else:
        st.sidebar.error("Hardcoded file `my_questions.xlsx` not found on GitHub repository.")

elif quiz_mode == "Upload a Custom CSV File 📤":
    uploaded_file = st.sidebar.file_uploader("Upload your MCQ CSV file", type=["csv"])
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        if not all(col in df.columns for col in required_cols):
            st.error(f"Uploaded CSV must contain: {', '.join(required_cols)}")
        else:
            questions = df.to_dict(orient="records")
            st.sidebar.success(f"Processed {len(questions)} items!")
            ready_to_load = True

# --- 4. MAIN QUIZ ENGINE ---
if ready_to_load and len(questions) > 0:
    if not st.session_state.quiz_started:
        st.info(f"📋 Ready with {len(questions)} items.")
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
            true_correct_text = options_map.get(raw_correct.upper(), raw_correct)

            for letter, option_text in options_map.items():
                if st.button(option_text, key=f"q_{idx}_{letter}", use_container_width=True):
                    if not st.session_state.answered:
                        st.session_state.answered = True
                        if option_text.lower() == true_correct_text.lower():
                            st.session_state.score += 1
                            st.session_state.feedback = "✅ Correct!"
                        else:
                            st.session_state.feedback = f"❌ Incorrect. The correct answer was: **{true_correct_text}**"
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
                    st.write(current_q.get("Explanation", "No explanation provided."))
        else:
            st.success("🎉 Session Finished!")
            st.metric(label="Final Score", value=f"{st.session_state.score} / {len(active_qs)}")
            if st.button("🔄 Restart Set"):
                reset_quiz()
                st.rerun()