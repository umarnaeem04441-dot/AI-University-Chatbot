
import os
import re
from pathlib import Path

import streamlit as st
from google import genai
from dotenv import load_dotenv


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
except (KeyError, FileNotFoundError):
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

DATA_FILE = BASE_DIR / "data.txt"

st.set_page_config(
    page_title="AI University Chatbot",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. GEMINI CLIENT
# ==========================================

@st.cache_resource
def get_gemini_client():

    if not GEMINI_API_KEY:
        return None

    return genai.Client(api_key=GEMINI_API_KEY)


client = get_gemini_client()


# ==========================================
# 3. CUSTOM CSS
# ==========================================

st.markdown("""
<style>

.stApp {
    background: #f4f7fc;
}

.main-title {
    text-align: center;
    font-size: 36px;
    font-weight: 800;
    color: #2563eb;
    margin-top: 10px;
}

.subtitle {
    text-align: center;
    font-size: 15px;
    color: #64748b;
    margin-bottom: 25px;
}

[data-testid="stSidebar"] {
    background-color: #e8effb;
}

.stChatMessage {
    border-radius: 15px;
    padding: 15px;
}

div[data-testid="stChatInput"] {
    border-radius: 15px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 4. HEADER
# ==========================================

st.markdown(
    '<div class="main-title">🎓 AI University Chatbot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Your Smart University Information Assistant'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# 5. LOAD UNIVERSITY DATA
# ==========================================

@st.cache_data
def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError("data.txt file not found!")

    content = DATA_FILE.read_text(encoding="utf-8")

    if not content.strip():
        raise ValueError("data.txt is empty!")

    return content


def parse_sections(data):

    sections = {}
    current_section = "General"
    sections[current_section] = []

    for line in data.splitlines():

        line = line.strip()

        if not line:
            continue

        # Detect section headings
        if line.endswith(":") and len(line) < 60:

            current_section = line[:-1].strip()

            sections.setdefault(current_section, [])

        else:

            sections[current_section].append(line)

    return {
        name: "\n".join(lines)
        for name, lines in sections.items()
    }


# ==========================================
# 6. SMART QUESTION SEARCH
# ==========================================

TOPIC_KEYWORDS = {

    "university": [
        "university name", "name of university",
        "what is iub", "about iub",
        "tell me about university",
        "university introduction"
    ],

    "location": [
        "location", "where", "address",
        "city", "located", "where is iub"
    ],

    "programs": [
        "program", "programs", "degree",
        "degrees", "course", "courses",
        "bs computer science",
        "software engineering",
        "information technology",
        "what can i study",
        "what do you offer"
    ],

    "departments": [
        "department", "departments",
        "faculty", "academic department"
    ],

    "admission": [
        "admission", "apply", "application",
        "how to get admission",
        "admission procedure",
        "enrollment", "documents required"
    ],

    "facilities": [
        "facilities", "library", "computer lab",
        "sports", "hostel", "cafeteria",
        "campus facilities"
    ],

    "fees": [
        "fee", "fees", "tuition",
        "fee structure", "semester fee",
        "charges"
    ]

}


SECTION_MAPPING = {

    "university": ["University Name", "About"],

    "location": ["Location"],

    "programs": ["Programs", "Degree Programs"],

    "departments": ["Departments"],

    "admission": ["Admission Procedure"],

    "facilities": ["Facilities"],

    "fees": ["Fees", "Fee Structure"]

}


def detect_topics(question):

    question = question.lower()

    matched = []

    for topic, keywords in TOPIC_KEYWORDS.items():

        if any(keyword in question for keyword in keywords):

            matched.append(topic)

    return matched


def search_data(question, sections, previous_question=None):

    topics = detect_topics(question)

    # Use previous topic for short follow-up questions
    if not topics and previous_question:

        topics = detect_topics(previous_question)

    if not topics:
        return ""

    relevant_sections = []

    for topic in topics:

        section_names = SECTION_MAPPING.get(topic, [])

        for section_name in section_names:

            for actual_name, content in sections.items():

                if actual_name.lower() == section_name.lower():

                    if content.strip() and content not in relevant_sections:

                        relevant_sections.append(
                            f"{actual_name}:\n{content}"
                        )

    return "\n\n".join(relevant_sections)


# ==========================================
# 7. GEMINI RESPONSE GENERATION
# ==========================================

def generate_answer(question, relevant_data, history):

    if client is None:

        return "API key missing. Please configure your .env file."

    conversation = ""

    for message in history[-6:]:

        role = message["role"].upper()

        conversation += (
            f"{role}: {message['content']}\n"
        )

    prompt = f"""
You are the official-style AI University Information Assistant
for The Islamia University of Bahawalpur (IUB).

YOUR RESPONSIBILITIES:

1. Answer questions clearly and politely.
2. Understand English and Roman Urdu.
3. Answer in the language used by the user.
4. Use only the university information provided below.
5. Never invent university fees, dates, contacts,
   admission requirements or other facts.
6. If information is missing, reply exactly:

Ye info mere paas nahi hai, please university office se rabta karein

7. Use bullet points for lists.
8. Keep answers easy to understand.
9. If the user asks a follow-up question,
   use the conversation history for context.
10. Do not claim to be an official university representative.

AVAILABLE UNIVERSITY INFORMATION:

{relevant_data}

PREVIOUS CONVERSATION:

{conversation}

CURRENT USER QUESTION:

{question}

Now provide the best accurate answer.
"""

    try:

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        if response.text:

            return response.text.strip()

        return "Sorry, I could not generate an answer."

    except Exception as error:

        st.error(
            f"Gemini API Error: {error}"
        )

        return "Sorry, something went wrong. Please try again."


# ==========================================
# 8. LOAD DATA AND HANDLE ERRORS
# ==========================================

try:

    university_data = load_data()

    university_sections = parse_sections(university_data)

except (FileNotFoundError, ValueError) as error:

    st.error(str(error))

    st.info(
        "Please create data.txt in the same folder as chatbot.py."
    )

    st.stop()


if client is None:

    st.warning(
        "Gemini API key is missing. Please configure your .env file."
    )

    st.stop()


# ==========================================
# 9. SESSION STATE
# ==========================================

if "messages" not in st.session_state:

    st.session_state.messages = []


# ==========================================
# 10. SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🎓 University Assistant")

    st.write(
        "Ask anything about your university."
    )

    st.divider()

    st.subheader("Available Information")

    st.markdown("""
    - 🏛️ University Introduction
    - 📍 University Location
    - 📚 Degree Programs
    - 🏢 Departments
    - 📝 Admission Procedure
    - 🏫 Campus Facilities
    """)

    st.divider()

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()

    st.divider()

    st.caption("AI University Chatbot")

    st.caption("Powered by Google Gemini")


# ==========================================
# 11. DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ==========================================
# 12. CHAT INPUT
# ==========================================

user_question = st.chat_input(
    "Ask your university question..."
)


if user_question:

    with st.chat_message("user"):

        st.markdown(user_question)

    st.session_state.messages.append({

        "role": "user",
        "content": user_question

    })

    # Find previous user question for follow-ups
    previous_question = None

    for old_message in reversed(
        st.session_state.messages[:-1]
    ):

        if old_message["role"] == "user":

            previous_question = old_message["content"]

            break

    # Search relevant university information
    relevant_data = search_data(
        user_question,
        university_sections,
        previous_question
    )

    # Generate response
    if not relevant_data:

        answer = (
            "Ye info mere paas nahi hai, "
            "please university office se rabta karein"
        )

    else:

        with st.spinner(
            "🎓 Searching university information..."
        ):

            answer = generate_answer(
                user_question,
                relevant_data,
                st.session_state.messages[:-1]
            )

    with st.chat_message("assistant"):

        st.markdown(answer)

    st.session_state.messages.append({

        "role": "assistant",
        "content": answer

    })
