import os
import streamlit as st
from dotenv import load_dotenv

# Reload environment secrets dynamically
load_dotenv(override=True)

from src.generator import compile_quiz_data
from src.database import setup_and_populate_db

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# 1. Warm-up and initialize the vector DB with our offline facts on startup
@st.cache_resource
def prepare_knowledge_base():
    setup_and_populate_db()

prepare_knowledge_base()

# 2. Set Page configurations
st.set_page_config(
    page_title="Statupbox Sports Quiz Agent",
    page_icon="🏆",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Inject custom CSS for premium design
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');

/* Apply Outfit font globally */
html, body, [class*="css"], .stText, .stMarkdown, .stButton {
    font-family: 'Outfit', sans-serif;
}

/* Premium Sky Blue Gradient Background for entire app */
.stApp {
    background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 50%, #7dd3fc 100%) !important;
    color: #0f172a !important;
}

/* Styled sidebar with matching sky blue gradient */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #e0f2fe 0%, #bae6fd 100%) !important;
    border-right: 1px solid rgba(14, 165, 233, 0.2);
}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
    color: #0f172a !important;
    font-weight: 600;
}
section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] span {
    color: #0f172a !important;
}

/* Force standard widgets to have dark text in the main body */
[data-testid="stWidgetLabel"] {
    color: #1e293b !important;
}
div[role="radiogroup"] label {
    color: #0f172a !important;
    font-weight: 500;
}

/* Golden gradient title */
.main-title {
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #bf953f 0%, #fcf6ba 50%, #aa771c 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center;
    margin-bottom: 0.2rem;
    padding-bottom: 0.5rem;
}

.subtitle {
    text-align: center;
    color: #334155;
    margin-bottom: 2rem;
    font-size: 1.1rem;
    font-weight: 500;
}

/* Styled glassmorphism containers for questions */
.question-container {
    background: rgba(255, 255, 255, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.4);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 24px;
    box-shadow: 0 10px 25px rgba(15, 23, 42, 0.06);
    backdrop-filter: blur(10px);
    transition: transform 0.2s ease-in-out, border-color 0.2s ease-in-out;
}

.question-container:hover {
    transform: translateY(-2px);
    border-color: rgba(14, 165, 233, 0.3);
}

.question-num {
    font-size: 0.9rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #0284c7;
    margin-bottom: 8px;
}

.question-text {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 18px;
    line-height: 1.4;
}

/* Feedback blocks with solid readable text on sky blue */
.feedback-box {
    padding: 16px;
    border-radius: 12px;
    margin-top: 15px;
    font-size: 0.95rem;
    line-height: 1.5;
}

.feedback-correct {
    background-color: rgba(220, 252, 231, 0.85);
    border-left: 5px solid #16a34a;
    color: #14532d;
    border-top: 1px solid rgba(22, 163, 74, 0.2);
    border-right: 1px solid rgba(22, 163, 74, 0.2);
    border-bottom: 1px solid rgba(22, 163, 74, 0.2);
}

.feedback-incorrect {
    background-color: rgba(254, 226, 226, 0.85);
    border-left: 5px solid #dc2626;
    color: #7f1d1d;
    border-top: 1px solid rgba(220, 38, 38, 0.2);
    border-right: 1px solid rgba(220, 38, 38, 0.2);
    border-bottom: 1px solid rgba(220, 38, 38, 0.2);
}

.explanation-title {
    font-weight: 700;
    margin-bottom: 4px;
}

.score-badge {
    background: linear-gradient(135deg, #0284c7, #0ea5e9);
    color: white;
    padding: 8px 16px;
    border-radius: 50px;
    font-weight: 700;
    display: inline-block;
    margin-bottom: 20px;
    box-shadow: 0 4px 15px rgba(14, 165, 233, 0.2);
}

</style>
""", unsafe_allow_html=True)

# App Title & Subtitle
st.markdown('<div class="main-title">🏆 AI SPORTS QUIZ GENERATOR</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Factually-grounded quizzes using Retrieval-Augmented Generation (ChromaDB + Web Search)</div>', unsafe_allow_html=True)

# 3. Sidebar inputs
st.sidebar.markdown("### ⚙️ Generation Panel")

# Supported sports list
sports_list = ["Cricket", "Football", "Badminton", "Tennis", "Basketball"]
sport_choice = st.sidebar.selectbox("Select Sport", sports_list)

# Difficulty settings
difficulty = st.sidebar.select_slider("Select Difficulty", options=["Easy", "Medium", "Hard"])

# Number of questions slider
num_questions = st.sidebar.slider("Number of Questions", min_value=2, max_value=5, value=4)

# Dynamic provider selection
available_providers = []
if GEMINI_API_KEY:
    available_providers.append("Gemini")
if OPENAI_API_KEY:
    available_providers.append("OpenAI")

# If no keys configured, show a helper configuration in sidebar
if not available_providers:
    st.sidebar.warning("⚠️ No API Key found in .env file! Please add GEMINI_API_KEY or OPENAI_API_KEY.")
    # Fallback selectbox so they know what they are missing
    selected_provider = st.sidebar.selectbox("Provider Override", ["Gemini", "OpenAI"], disabled=True)
else:
    # If both keys exist, allow choice. Otherwise stick with the available one.
    selected_provider = st.sidebar.selectbox("Select LLM Provider", available_providers)

# 4. Initialize session state to remember quizzes across page interactions
if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = None
if "quiz_text" not in st.session_state:
    st.session_state.quiz_text = None
if "quiz_context" not in st.session_state:
    st.session_state.quiz_context = None
if "user_answers" not in st.session_state:
    st.session_state.user_answers = {}

# Button to trigger compilation pipeline
generate_pressed = st.sidebar.button("⚡ Generate Quiz", use_container_width=True)

if generate_pressed:
    if not available_providers:
        st.error("Cannot generate quiz. Please configure your API key in the `.env` file first.")
    else:
        with st.spinner("Fetching historical facts from ChromaDB & crawling the live web..."):
            try:
                # Reset previous answers
                st.session_state.user_answers = {}
                
                questions, text_output, context_used = compile_quiz_data(
                    sport=sport_choice,
                    difficulty=difficulty,
                    provider=selected_provider,
                    num_questions=num_questions
                )
                
                st.session_state.quiz_questions = questions
                st.session_state.quiz_text = text_output
                st.session_state.quiz_context = context_used
                
                if not questions:
                    st.warning("No questions could be parsed. The model output might have been unstructured. Please try again.")
                else:
                    st.success(f"Successfully generated {len(questions)} questions!")
            except Exception as e:
                st.error(f"Failed to generate quiz: {e}")

# 5. Display the generated quiz
if st.session_state.quiz_questions:
    questions = st.session_state.quiz_questions
    
    # Calculate score
    correct_count = 0
    attempted_count = 0
    for idx in range(len(questions)):
        if idx in st.session_state.user_answers:
            attempted_count += 1
            if st.session_state.user_answers[idx] == questions[idx]["correct"]:
                correct_count += 1
                
    st.subheader(f"Current Quiz: {sport_choice} ({difficulty})")
    
    # Render score badge
    if attempted_count > 0:
        st.markdown(f'<div class="score-badge">Your Score: {correct_count} / {len(questions)}</div>', unsafe_allow_html=True)
    else:
        st.info("💡 Click on the option cards to select your answers and get instant feedback!")

    # Display questions
    for idx, q in enumerate(questions):
        st.markdown(f"""
        <div class="question-container">
            <div class="question-num">Question {idx + 1} of {len(questions)}</div>
            <div class="question-text">{q['question']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Render the options using radio buttons
        options_list = [f"A) {q['options']['A']}", f"B) {q['options']['B']}", f"C) {q['options']['C']}", f"D) {q['options']['D']}"]
        
        # Determine index of current selection if any
        current_sel_idx = None
        if idx in st.session_state.user_answers:
            ans_letter = st.session_state.user_answers[idx]
            current_sel_idx = ["A", "B", "C", "D"].index(ans_letter)
            
        selected_option = st.radio(
            f"Select Option for Q{idx+1}:",
            options=options_list,
            index=current_sel_idx,
            key=f"q_radio_{idx}",
            label_visibility="collapsed"
        )
        
        # Update answer in session state
        selected_letter = selected_option[0] # Extracted A, B, C, or D
        st.session_state.user_answers[idx] = selected_letter
        
        # Show Feedback Box
        if idx in st.session_state.user_answers:
            chosen = st.session_state.user_answers[idx]
            correct = q["correct"]
            is_correct = (chosen == correct)
            
            if is_correct:
                st.markdown(f"""
                <div class="feedback-box feedback-correct">
                    <div class="explanation-title">✔️ Correct!</div>
                    <div>{q['explanation']}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="feedback-box feedback-incorrect">
                    <div class="explanation-title">❌ Incorrect (You chose {chosen}, Correct answer is {correct})</div>
                    <div>{q['explanation']}</div>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("<br><hr><br>", unsafe_allow_html=True)

    # 6. Actionable copy-paste to socials section
    st.subheader("📤 Share Quiz to Socials")
    st.write("Here is the copy-paste friendly raw output for your social media channels:")
    st.text_area("Social Format Output", value=st.session_state.quiz_text, height=250)

    # 7. Expandable window showcasing the "ground truth context" for audit purposes
    with st.expander("🔍 Inspect Ground Truth (RAG Context Used)"):
        st.write("Below is the factual context compiled from ChromaDB and Live Web Search. The LLM was strictly constrained to make questions based only on this context.")
        st.code(st.session_state.quiz_context, language="markdown")
        
else:
    # Landing state
    st.markdown("""
    <div style="background: rgba(255, 255, 255, 0.55); border: 1px dashed rgba(14, 165, 233, 0.4); padding: 40px; border-radius: 16px; text-align: center; margin-top: 2rem;">
        <span style="font-size: 3rem;">👋</span>
        <h3 style="margin-top: 15px; color: #0f172a;">Welcome to the Sports Quiz Generation Agent</h3>
        <p style="color: #334155; max-width: 500px; margin: 10px auto;">
            Configure your desired sport, difficulty, and provider in the sidebar, and click <strong>Generate Quiz</strong> to build a factually grounded interactive sports quiz!
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Add quick warning if keys are missing
    if not OPENAI_API_KEY and not GEMINI_API_KEY:
        st.warning("⚠️ **API Keys Missing**: We found neither `OPENAI_API_KEY` nor `GEMINI_API_KEY` in environment variables. Please create a `.env` file in the project folder with your keys to enable generator features.")
