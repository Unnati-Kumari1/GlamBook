import streamlit as st
from chatbot import get_chatbot_response

st.set_page_config(
    page_title="GlamBook Beauty Assistant",
    page_icon="G",
    layout="wide"
)

st.title("GlamBook")
st.subheader("Beauty Assistant")
st.caption("Your personal assistant for parlour and beauty services.")

if "beauty_chat_history" not in st.session_state:
    st.session_state.beauty_chat_history = []

# Welcome message
if not st.session_state.beauty_chat_history:
    st.info(
        "Hello! Welcome to GlamBook. "
        "Ask me about facial, waxing, hair care, "
        "makeup, salon services or bookings."
    )

# Display previous messages
for role, message in st.session_state.beauty_chat_history:

    with st.chat_message(role):
        st.write(message)

# User input
user_message = st.chat_input(
    "Ask about beauty services..."
)

if user_message:

    st.session_state.beauty_chat_history.append(
        ("user", user_message)
    )

    with st.chat_message("user"):
        st.write(user_message)

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):
            answer = get_chatbot_response(user_message)

        st.write(answer)

    st.session_state.beauty_chat_history.append(
        ("assistant", answer)
    )

if st.button("Clear Chat"):
    st.session_state.beauty_chat_history = []
    st.rerun()