import os, uuid
import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Lumen & Co. Support", page_icon="💬")
st.title("🛍️ Ecommerce Customer Support")
st.caption("Policy answers · Order lookup · Human-approved refunds")
view = st.sidebar.radio("View", ("Customer chat", "Reviewer console"))

if "history" not in st.session_state:
    st.session_state.history = []
if "pending_approvals" not in st.session_state:
    st.session_state.pending_approvals = []

if view == "Customer chat":
    customer = st.sidebar.text_input("Customer ID", "CUST-1001")
    #thread = st.sidebar.text_input("Conversation ID", f"{customer}-default")
    thread = f"{customer}-{uuid.uuid4()}"
    for role, content in st.session_state.history:
        st.chat_message(role).write(content)

    if prompt := st.chat_input("How can we help?"):
        st.session_state.history.append(("user", prompt))
        st.chat_message("user").write(prompt)
        try:
            response = requests.post(
                f"{API}/chat",
                json={"customer_id": customer, "message": prompt, "thread_id": thread},
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()
            answer = data["answer"]
            if data.get("pending_approval"):
                st.session_state.pending_approvals.append(
                    {
                        "thread_id": data["thread_id"],
                        "approval_request": data.get("approval_request", [])
                    }
                )
                st.chat_message("assistant").write("Your refund request has been sent to a reviewer for a decision.")
            else:
                st.chat_message("assistant").write(answer)
            st.session_state.history.append(("assistant", answer))
            if data.get("sources"):
                st.caption("Sources: " + ", ".join(data["sources"]))
        except requests.RequestException as exc:
            st.error(f"API unavailable: {exc}")

else:
    st.subheader("Pending approval requests")
    st.warning("Demo only: this reviewer console is not authenticated and must not be exposed to customers.")
    if not st.session_state.pending_approvals:
        st.info("There are no pending requests in this session.")

    for index, pending in enumerate(st.session_state.pending_approvals):
        thread_id = pending["thread_id"]
        with st.container(border=True):
            st.write(f"**Thread:** {thread_id}")
            st.json(pending["approval_request"])
            approve_col, reject_col = st.columns(2)
            decision = None
            if approve_col.button("Approve", key=f"approve-{index}-{thread_id}"):
                decision = "approve"
            if reject_col.button("Reject", key=f"reject-{index}-{thread_id}"):
                decision = "reject"

            if decision:
                try:
                    response = requests.post(
                        f"{API}/approve",
                        json={"thread_id": thread_id, "decision": decision},
                        timeout=120,
                    )
                    response.raise_for_status()
                    result = response.json()
                    st.session_state.pending_approvals.pop(index)
                    st.success(f"Request {decision}d.")
                    if result.get("answer"):
                        st.write(result["answer"])
                    if result.get("tool_result"):
                        st.json(result["tool_result"])
                    st.rerun()
                except requests.RequestException as exc:
                    st.error(f"Could not submit reviewer decision: {exc}")

with st.sidebar:
    if st.button("🗑️ Clear History"):
        st.session_state.history = []
        st.session_state.pending_approvals = []
        st.rerun()
