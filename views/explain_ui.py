import streamlit as st

from modules.explain import QUESTIONS, explain_result


def explain_section(result):
    st.markdown("**Explanation assistant**")
    st.caption("Offline, rule-based help text. It is not a chatbot and gives no verdict.")
    with st.expander("Explain these results in simple words"):
        for name, text in explain_result(result):
            st.markdown(f"**{name}**")
            st.write(text)
    question = st.selectbox("Common questions", list(QUESTIONS), index=None,
                            placeholder="Choose a question", key="explain_question")
    if question:
        st.info(QUESTIONS[question])
