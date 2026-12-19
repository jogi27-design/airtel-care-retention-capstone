"""Streamlit care console (Part E) — optional UI."""
import streamlit as st

from guards import guard_input


def answer_question(question: str) -> str:
    decision = guard_input(question)
    if decision != "allow":
        return "Request blocked by guard: %s" % decision
    return "Thanks — a care agent will follow up on your telecom question."


if __name__ == "__main__":
    st.title("Airtel Care Assistant")
    q = st.text_input("Your question")
    if q:
        st.write(answer_question(q))