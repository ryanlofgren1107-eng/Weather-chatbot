import streamlit as st
from dotenv import load_dotenv

from agent import answer_weather_question
from security import validate_weather_request, check_rate_limit

load_dotenv()

st.set_page_config(page_title="WT Weather Bot", page_icon="🌤️", layout="centered")
st.title("🌤️ AI Weather Bot")
st.caption("Live city weather and five-day forecasts • Powered by Grok-4.7 + OpenWeather")

with st.sidebar:
    st.subheader("About")
    st.write("Ask about current weather or the five-day forecast for a city.")
    st.info("This assistant is restricted to weather-related questions.")
    st.caption("Do not enter passwords, API keys, or other secrets.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "request_times" not in st.session_state:
    st.session_state.request_times = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Example: What's the weather in Amarillo right now?")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        allowed, reason = validate_weather_request(prompt)
        if not allowed:
            response = reason
            st.warning(response)
        elif not check_rate_limit(st.session_state.request_times):
            response = "You've reached the request limit for this session. Please wait a minute before asking again."
            st.warning(response)
        else:
            with st.spinner("Checking the weather..."):
                try:
                    response = answer_weather_question(prompt)
                    st.markdown(response)
                except Exception:
                    # Keep provider errors and secrets out of the UI.
                    response = (
                        "I couldn't retrieve the weather just now. Please check that the "
                        "API keys are configured and try again."
                    )
                    st.error(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
