import os
import random
import streamlit as st
from debate_engine import run_debate, MOCK_MODE

st.set_page_config(page_title="AI Debate Arena", page_icon="🎙️", layout="centered")

st.title("🎙️ Multi-Agent Debate Arena")
st.caption("Two AI agents argue opposite sides of any topic. A third agent judges.")

TEST_TOPICS = [
    "Should companies require human review of all AI-generated code before merging?",
    "Will AI agents replace software QA engineers within the next 5 years?",
    "Should companies mandate return-to-office over permanent remote work?",
    "Should performance reviews be scored by AI instead of managers?",
    "Should students be allowed to use AI tools like Claude or ChatGPT for homework?",
    "Should coding be a mandatory subject in schools from age 10?",
    "Should India implement a Uniform Civil Code nationwide?",
    "Should India move to a \"one nation, one election\" system for state and national elections?",
    "Should social media platforms verify the age of every user before allowing sign-up?",
    "Is a four-day work week better for productivity than a five-day week?",
]

if "topic_input" not in st.session_state:
    st.session_state.topic_input = ""

with st.sidebar:
    st.header("Settings")
    rounds = st.slider("Total rounds (1 = openings only)", 1, 4, 3)
    st.markdown("---")
    st.markdown(
        "**How it works**\n\n"
        "1. Advocate opens in favor\n"
        "2. Critic opens against\n"
        "3. N rounds of rebuttal\n"
        "4. Judge delivers a verdict"
    )
    st.markdown("---")
    if st.button("🎲 Random test topic", use_container_width=True):
        st.session_state.topic_input = random.choice(TEST_TOPICS)

topic = st.text_input(
    "Debate topic",
    placeholder="e.g. Should companies mandate a 4-day work week?",
    key="topic_input",
)
run = st.button("Run Debate", type="primary", use_container_width=True)

AVATAR = {"Advocate": "🟢", "Critic": "🔴", "Judge": "⚖️"}

if run and topic.strip():
    placeholder = st.container()

    def on_update(role, text):
        with placeholder:
            if role == "Judge":
                st.markdown("---")
                st.subheader("⚖️ Judge's Verdict")
                st.markdown(text)
            else:
                with st.chat_message(role, avatar=AVATAR.get(role, "🤖")):
                    st.markdown(f"**{role}**")
                    st.markdown(text)

    with st.spinner("Agents are debating..."):
        run_debate(topic, rounds=rounds, on_update=on_update)

elif run:
    st.warning("Enter a topic first.")
