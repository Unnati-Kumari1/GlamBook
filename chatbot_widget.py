import hashlib
import io

import streamlit as st
from streamlit_mic_recorder import speech_to_text

from chatbot import stream_chatbot_response


def _queue_message(message):
    """Queue a message; never call Ollama inside a Streamlit callback."""
    clean_message = (message or "").strip()
    if not clean_message:
        return

    st.session_state.glambook_chat_history.append(
        {"role": "user", "content": clean_message}
    )
    st.session_state.glambook_pending_message = clean_message
    st.session_state.glambook_message_input = ""


def _queue_typed_message():
    _queue_message(st.session_state.get("glambook_message_input", ""))


def _make_speech_audio(text):
    """Generate audio only when the speaker button is clicked."""
    try:
        from gtts import gTTS

        audio_buffer = io.BytesIO()
        gTTS(text=text, lang="hi").write_to_fp(audio_buffer)
        return audio_buffer.getvalue()
    except Exception as error:
        print(f"GlamBook text-to-speech error: {error}")
        return None


def _render_pending_response():
    """Stream the queued response into the open chat, then save it."""
    message = st.session_state.get("glambook_pending_message")
    if not message:
        return

    st.session_state.glambook_pending_message = None
    response_placeholder = st.empty()

    try:
        with st.spinner("GlamBook is typing..."):
            reply = response_placeholder.write_stream(
                stream_chatbot_response(message)
            )

        reply = str(reply or "").strip()
        if not reply:
            reply = "Sorry, I couldn't prepare a response. Please try again."

    except Exception as error:
        print(f"GlamBook chatbot error: {error}")
        reply = (
            "Sorry, the assistant is temporarily unavailable. "
            "Please check that Ollama is running and try again."
        )

    st.session_state.glambook_chat_history.append(
        {"role": "assistant", "content": reply}
    )
    st.rerun()


def render_floating_chatbot():
    """Floating GlamBook assistant with streamed text and voice input."""

    defaults = {
        "glambook_chat_history": [],
        "glambook_tts_audio": None,
        "glambook_tts_index": None,
        "glambook_last_voice_hash": None,
        "glambook_message_input": "",
        "glambook_pending_message": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    st.markdown(
        """
        <style>
        /* Keep the app itself fully visible; do not apply blur to the backdrop. */
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stAppViewContainer"] > .main {
            filter: none !important;
            opacity: 1 !important;
        }

        /* Floating burgundy launcher */
        div[data-testid="stPopover"] button[data-testid="stPopoverButton"],
        div[data-testid="stPopover"] > button,
        div[data-testid="stPopover"] > div > button {
            position: fixed !important;
            right: 24px !important;
            bottom: 24px !important;
            top: auto !important;
            left: auto !important;
            width: 64px !important;
            min-width: 64px !important;
            max-width: 64px !important;
            height: 64px !important;
            min-height: 64px !important;
            padding: 0 !important;
            border: 3px solid #ffffff !important;
            border-radius: 50% !important;
            background: #70213A !important;
            color: #ffffff !important;
            font-size: 30px !important;
            line-height: 1 !important;
            box-shadow: 0 8px 22px rgba(55, 12, 29, .35) !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            z-index: 100000 !important;
        }

        /* Chat popup */
        [data-testid="stPopoverBody"],
        div[data-baseweb="popover"],
        div[data-testid="stPopover"] [data-testid="stPopoverBody"] {
            position: fixed !important;
            right: 24px !important;
            bottom: 104px !important;
            top: auto !important;
            left: auto !important;
            transform: none !important;
            margin: 0 !important;
            width: min(390px, calc(100vw - 36px)) !important;
            max-width: calc(100vw - 36px) !important;
            max-height: min(72vh, 650px) !important;
            overflow-y: auto !important;
            z-index: 100001 !important;
            background: #ffffff !important;
            border: 2px solid #70213A !important;
            border-radius: 18px !important;
            box-shadow: 0 10px 35px rgba(55, 12, 29, .28) !important;
            filter: none !important;
            opacity: 1 !important;
        }

        [data-testid="stPopover"] {
            position: static !important;
            overflow: visible !important;
        }

        .glambook-chatbot-heading {
            color: #70213A !important;
            font-weight: 800 !important;
            font-size: 20px !important;
        }

        [data-testid="stPopoverBody"] input,
        div[data-baseweb="popover"] input {
            border: 1px solid #d9b7c4 !important;
            border-radius: 22px !important;
            min-height: 46px !important;
            padding: 0 14px !important;
        }

        [data-testid="stPopoverBody"] button[kind="secondary"],
        [data-testid="stPopoverBody"] button[kind="primary"],
        div[data-baseweb="popover"] button[kind="secondary"],
        div[data-baseweb="popover"] button[kind="primary"] {
            width: 54px !important;
            min-width: 54px !important;
            max-width: 54px !important;
            height: 46px !important;
            min-height: 46px !important;
            padding: 0 !important;
            border: 1px solid #70213A !important;
            border-radius: 14px !important;
            background: #fff4f7 !important;
            color: #70213A !important;
            font-size: 23px !important;
            font-weight: 800 !important;
            overflow: visible !important;
        }

        [data-testid="stPopoverBody"] button p,
        div[data-baseweb="popover"] button p {
            color: #70213A !important;
            white-space: nowrap !important;
            overflow: visible !important;
            margin: 0 !important;
        }

        [data-testid="stPopoverBody"] [data-testid="stHorizontalBlock"],
        div[data-baseweb="popover"] [data-testid="stHorizontalBlock"] {
            gap: 8px !important;
            align-items: center !important;
        }

        @media (max-width: 600px) {
            [data-testid="stPopoverBody"],
            div[data-baseweb="popover"] {
                right: 12px !important;
                bottom: 92px !important;
                width: calc(100vw - 24px) !important;
                max-width: calc(100vw - 24px) !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.popover("💬", help="Open GlamBook Assistant"):
        st.markdown(
            '<div class="glambook-chatbot-heading">GlamBook Assistant</div>',
            unsafe_allow_html=True,
        )
        st.caption("Ask me about parlours, beauty services and bookings.")

        chat_area = st.container(height=300)
        with chat_area:
            if not st.session_state.glambook_chat_history:
                st.markdown(
                    "Hi! 👋 Welcome to GlamBook. How can I help you with "
                    "beauty services or parlour bookings?"
                )

            for index, item in enumerate(st.session_state.glambook_chat_history):
                with st.chat_message(item["role"]):
                    if item["role"] == "assistant":
                        response_col, speaker_col = st.columns([10, 1])
                        with response_col:
                            st.markdown(item["content"])
                        with speaker_col:
                            if st.button(
                                "🔊",
                                key=f"glambook_speak_{index}",
                                help="Listen to this response",
                            ):
                                audio_data = _make_speech_audio(item["content"])
                                if audio_data:
                                    st.session_state.glambook_tts_audio = audio_data
                                    st.session_state.glambook_tts_index = index
                                else:
                                    st.warning(
                                        "Could not create audio. Check your internet connection."
                                    )
                    else:
                        st.markdown(item["content"])

                    if (
                        item["role"] == "assistant"
                        and st.session_state.glambook_tts_audio
                        and st.session_state.glambook_tts_index == index
                    ):
                        st.audio(
                            st.session_state.glambook_tts_audio,
                            format="audio/mp3",
                        )

        text_col, send_col, mic_col = st.columns(
            [8.2, 1.35, 1.45],
            vertical_alignment="center",
        )

        with text_col:
            st.text_input(
                "Message",
                placeholder="Ask about facial, haircut...",
                label_visibility="collapsed",
                key="glambook_message_input",
                on_change=_queue_typed_message,
            )

        with send_col:
            st.button(
                "➤",
                key="glambook_send_button",
                help="Send message",
                type="secondary",
                use_container_width=True,
                on_click=_queue_typed_message,
            )

        with mic_col:
            spoken_message = speech_to_text(
                language="hi-IN",
                start_prompt="🎙️",
                stop_prompt="⏹️",
                just_once=True,
                key="glambook_voice_input",
            )

        if spoken_message and spoken_message.strip():
            voice_hash = hashlib.sha256(
                spoken_message.strip().encode("utf-8")
            ).hexdigest()

            if voice_hash != st.session_state.glambook_last_voice_hash:
                st.session_state.glambook_last_voice_hash = voice_hash
                _queue_message(spoken_message)

        if st.session_state.glambook_pending_message:
            _render_pending_response()

        if st.session_state.glambook_chat_history:
            if st.button("Clear chat", key="clear_glambook_chat"):
                st.session_state.glambook_chat_history = []
                st.session_state.glambook_tts_audio = None
                st.session_state.glambook_tts_index = None
                st.session_state.glambook_last_voice_hash = None
                st.session_state.glambook_pending_message = None
                st.rerun()