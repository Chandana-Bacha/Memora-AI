
import streamlit as st
from agent import MemoraAgent
from tickets import TicketManager


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Memora AI",
    page_icon="🧠",
    layout="wide"
)


# ---------------- LIGHT PURPLE THEME ----------------

st.markdown("""
<style>

/* Main application */

.stApp {
    background: #FAF9FF;
    color: #25213B;
    font-family: 'Segoe UI', sans-serif;
}

/* Main content spacing */

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: #F1ECFF !important;
    border-right: 1px solid #E4D9FF;
}

[data-testid="stSidebar"] > div {
    background: #F1ECFF !important;
}

[data-testid="stSidebar"] * {
    color: #33245B;
}

[data-testid="stSidebar"] h1 {
    color: #6D28D9 !important;
    font-weight: 800;
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #4C1D95 !important;
}

/* Sidebar navigation */

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 8px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: #FFFFFF;
    border: 1px solid #E7DFFF;
    border-radius: 12px;
    padding: 10px 13px;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: #E9DFFF;
    border-color: #A78BFA;
}

/* Headings */

h1, h2, h3 {
    color: #35205F !important;
    font-weight: 750 !important;
}

/* Main title */

.main-title {
    font-size: 38px;
    font-weight: 800;
    color: #6D28D9;
    letter-spacing: -1px;
}

.subtitle {
    color: #77708E;
    font-size: 16px;
    margin-top: 5px;
}

/* Cards */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border: 1px solid #E9E2F8;
    border-radius: 16px;
    padding: 12px;
    box-shadow: 0 3px 12px rgba(75, 40, 130, 0.04);
}

/* Buttons */

.stButton > button,
.stFormSubmitButton > button {
    background: #7C3AED;
    color: #FFFFFF !important;
    border: none;
    border-radius: 11px;
    padding: 9px 18px;
    font-weight: 600;
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #6D28D9;
    color: #FFFFFF !important;
    border: none;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.2);
}

/* Inputs */

.stTextInput input,
.stTextArea textarea {
    background: #FFFFFF !important;
    color: #27213D !important;
    border: 1px solid #DDD2F5 !important;
    border-radius: 10px !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: #8B5CF6 !important;
    box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.12) !important;
}

/* Select boxes */

.stSelectbox [data-baseweb="select"] > div {
    background: #FFFFFF;
    border-color: #DDD2F5;
    border-radius: 10px;
}

/* Chat messages */

.stChatMessage {
    background: #FFFFFF;
    border: 1px solid #E9E2F8;
    border-radius: 16px;
    padding: 16px;
    margin-bottom: 12px;
    box-shadow: 0 3px 10px rgba(75, 40, 130, 0.04);
}

/* Chat input */

[data-testid="stChatInput"] {
    background: #FFFFFF;
    border: 1px solid #DDD2F5;
    border-radius: 14px;
}

[data-testid="stChatInput"] textarea {
    color: #27213D !important;
}

/* Expanders */

[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #E9E2F8;
    border-radius: 12px;
}

/* Alerts */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Metrics */

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E9E2F8;
    border-radius: 14px;
    padding: 14px;
}

[data-testid="stMetricValue"] {
    color: #6D28D9;
    font-weight: 750;
}

/* Dividers */

hr {
    border-color: #E5DDF4 !important;
}

/* Captions */

.stCaption {
    color: #817795;
}

/* Links */

a {
    color: #7C3AED !important;
}

/* Hide Streamlit branding */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SESSION INITIALIZATION ----------------

if "customer_id" not in st.session_state:
    st.session_state.customer_id = "CUST001"

if "agent" not in st.session_state:
    st.session_state.agent = MemoraAgent(
        customer_id=st.session_state.customer_id
    )

if "ticket_manager" not in st.session_state:
    st.session_state.ticket_manager = TicketManager()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_count" not in st.session_state:
    st.session_state.chat_count = 0

if "editing_memory" not in st.session_state:
    st.session_state.editing_memory = None

if "pending_invalidation" not in st.session_state:
    st.session_state.pending_invalidation = None


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.markdown("""
    <div style="padding:8px 0 12px 0;">
        <div style="font-size:34px;">🧠</div>
        <div style="
            font-size:27px;
            font-weight:850;
            color:#6D28D9;
            letter-spacing:-1px;">
            MEMORA
        </div>
        <div style="
            font-size:12px;
            color:#817795;
            letter-spacing:1px;">
            AI CUSTOMER SUPPORT
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.subheader("👤 Customer Account")

    with st.form("customer_form"):

        new_customer_id = st.text_input(
            "Enter Customer ID",
            value=st.session_state.customer_id,
            placeholder="Example: CUST001"
        )

        switch_button = st.form_submit_button(
            "Switch Customer",
            use_container_width=True
        )

    if switch_button:

        requested_id = new_customer_id.strip().upper()

        if not requested_id:
            st.error("Please enter a Customer ID.")

        elif requested_id == st.session_state.customer_id:
            st.info("This customer is already selected.")

        else:
            new_agent = None

            try:
                new_agent = MemoraAgent(
                    customer_id=requested_id
                )

                old_agent = st.session_state.agent

                st.session_state.agent = new_agent
                st.session_state.customer_id = requested_id

                st.session_state.messages = []
                st.session_state.chat_count = 0
                st.session_state.editing_memory = None
                st.session_state.pending_invalidation = None

                try:
                    old_agent.close()
                except Exception:
                    pass

                st.success(
                    f"Switched to {requested_id} successfully!"
                )

                st.rerun()

            except Exception as e:

                if new_agent is not None:
                    try:
                        new_agent.close()
                    except Exception:
                        pass

                st.error(f"Could not switch customer: {e}")

    st.caption(
        f"Active Customer: {st.session_state.customer_id}"
    )

    st.divider()

    st.subheader("Navigation")

    page = st.radio(
        "Choose a page",
        [
            "💬 Chat",
            "🧠 Memory Dashboard",
            "🎫 Support Tickets",
            "ℹ️ About Memora"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.metric(
        "Messages this session",
        st.session_state.chat_count
    )

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.chat_count = 0

        if hasattr(st.session_state.agent, "history"):
            st.session_state.agent.history = []

        st.rerun()

    st.divider()

    st.caption("⚡ Powered by Groq + Hindsight")


# ---------------- CHAT PAGE ----------------

if page == "💬 Chat":

    st.markdown(
        '<div class="main-title">Welcome to Memora 🧠</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Intelligent customer support that remembers every interaction.'
        '</div>',
        unsafe_allow_html=True
    )

    st.write("")

    st.info(
        f"👤 Currently helping customer: "
        f"**{st.session_state.customer_id}**"
    )

    if not st.session_state.messages:

        st.markdown("""
        <div style="
            background:linear-gradient(135deg,#F3E8FF,#FFFFFF);
            border:1px solid #E5D5FF;
            padding:22px;
            border-radius:16px;
            margin-bottom:18px;">
            <div style="font-size:26px;">👋 Welcome!</div>
            <div style="
                color:#594477;
                font-size:15px;
                margin-top:8px;">
                I'm Memora. I remember your previous support issues
                so you don't have to explain everything again.
            </div>
        </div>
        """, unsafe_allow_html=True)

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Describe your support issue..."):

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            with st.spinner("Memora is thinking..."):

                try:
                    response = st.session_state.agent.chat(prompt)
                    st.markdown(response)

                except Exception as e:

                    response = (
                        "Sorry, something went wrong. "
                        "Please try again."
                    )

                    st.error(f"Error: {e}")

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })

        st.session_state.chat_count += 1


# ---------------- MEMORY DASHBOARD ----------------

elif page == "🧠 Memory Dashboard":

    st.title("🧠 Memory Dashboard")

    st.write(
        f"Manage memories for customer: "
        f"**{st.session_state.customer_id}**"
    )

    st.info(
        "Invalidating a memory removes it from normal recall. "
        "It does not permanently delete it."
    )

    st.subheader("📚 Saved Memories")

    search_query = st.text_input(
        "🔍 Search your memories",
        placeholder="Search for something Memora remembers..."
    )

    try:

        result = st.session_state.agent.memory.list_memories()
        memories = result.items

        valid_memories = [
            item for item in memories
            if item.state == "valid"
            and item.fact_type == "world"
            and search_query.lower() in item.text.lower()
        ]

        if not valid_memories:
            st.info("No active memories found.")

        for item in valid_memories:

            with st.container(border=True):

                st.write(item.text)
                st.caption(f"Memory ID: {item.id}")

                if st.button(
                    "✏️ Edit Memory",
                    key=f"edit_{item.id}"
                ):

                    st.session_state.editing_memory = item.id
                    st.session_state.editing_text = item.text
                    st.rerun()

                if st.session_state.get("editing_memory") == item.id:

                    edited_text = st.text_area(
                        "Correct your memory:",
                        value=st.session_state.editing_text,
                        key=f"edit_text_{item.id}"
                    )

                    col1, col2 = st.columns(2)

                    with col1:

                        if st.button(
                            "💾 Save Changes",
                            key=f"save_{item.id}"
                        ):

                            if edited_text.strip():

                                try:

                                    st.session_state.agent.memory.edit_memory(
                                        item.id,
                                        edited_text.strip()
                                    )

                                    st.session_state.editing_memory = None

                                    st.success("Memory updated successfully!")
                                    st.rerun()

                                except Exception as e:
                                    st.error(f"Could not update memory: {e}")

                            else:
                                st.warning("Memory cannot be empty.")

                    with col2:

                        if st.button(
                            "❌ Cancel Edit",
                            key=f"cancel_edit_{item.id}"
                        ):

                            st.session_state.editing_memory = None
                            st.rerun()

                if st.button(
                    "🗑️ Invalidate Memory",
                    key=f"invalidate_{item.id}"
                ):

                    st.session_state.pending_invalidation = item.id
                    st.rerun()

                if st.session_state.get("pending_invalidation") == item.id:

                    st.warning(
                        "Are you sure you want to invalidate this memory?"
                    )

                    col1, col2 = st.columns(2)

                    with col1:

                        if st.button(
                            "✅ Yes, Confirm",
                            key=f"confirm_{item.id}"
                        ):

                            try:

                                st.session_state.agent.memory.invalidate_memory(
                                    item.id,
                                    "Invalidated by user through Memora dashboard"
                                )

                                st.session_state.pending_invalidation = None

                                st.success("Memory invalidated successfully!")
                                st.rerun()

                            except Exception as e:
                                st.error(f"Error: {e}")

                    with col2:

                        if st.button(
                            "❌ Cancel",
                            key=f"cancel_{item.id}"
                        ):

                            st.session_state.pending_invalidation = None
                            st.rerun()

    except Exception as e:

        st.error(f"Could not load memories: {e}")

    st.divider()

    st.subheader("➕ Add a Memory")

    with st.form("add_memory_form"):

        new_memory = st.text_area(
            "What should Memora remember?"
        )

        save_button = st.form_submit_button("Save Memory")

    if save_button:

        if new_memory.strip():

            try:

                st.session_state.agent.memory.save_memory(
                    new_memory.strip()
                )

                st.success("Memory saved successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not save memory: {e}")

        else:
            st.warning("Please enter a memory.")


# ---------------- SUPPORT TICKETS ----------------

elif page == "🎫 Support Tickets":

    st.title("🎫 Support Ticket Management")

    customer_id = st.session_state.customer_id
    ticket_manager = st.session_state.ticket_manager

    st.info(
        f"Managing tickets for customer: **{customer_id}**"
    )

    st.divider()

    st.subheader("🧹 Troubleshooting History Cleanup")

    st.write(
        "Remove duplicate troubleshooting entries "
        "from this customer's tickets."
    )

    if st.button(
        "🧹 Clean Duplicate History",
        key="clean_duplicate_history"
    ):

        try:

            removed_count = (
                ticket_manager.clean_duplicate_troubleshooting(
                    customer_id
                )
            )

            st.success(
                f"Cleanup completed! {removed_count} "
                "duplicate entries removed."
            )

            st.rerun()

        except Exception as e:
            st.error(f"Cleanup failed: {e}")

    st.divider()

    st.subheader("➕ Create New Ticket")

    with st.form("create_ticket_form"):

        issue = st.text_area(
            "Describe the customer's issue",
            placeholder="Example: Laptop Wi-Fi is disconnecting frequently..."
        )

        create_button = st.form_submit_button("Create Ticket")

    if create_button:

        if issue.strip():

            try:

                ticket_id = ticket_manager.create_ticket(
                    customer_id,
                    issue.strip()
                )

                st.success(
                    f"Ticket created successfully: {ticket_id}"
                )

                st.rerun()

            except Exception as e:
                st.error(f"Could not create ticket: {e}")

        else:
            st.warning("Please describe the issue.")

    st.divider()

    st.subheader("📋 Customer Ticket History")

    try:

        tickets = ticket_manager.get_tickets(customer_id)

        if not tickets:
            st.info("No tickets found for this customer.")

        for ticket in tickets:

            with st.container(border=True):

                st.write(f"### 🎫 {ticket['ticket_id']}")
                st.write(f"**Issue:** {ticket['issue']}")

                status = ticket["status"]

                if status == "Resolved":
                    st.success(f"Status: {status}")
                elif status == "In Progress":
                    st.warning(f"Status: {status}")
                else:
                    st.info(f"Status: {status}")

                st.caption(f"Created: {ticket['created_at']}")

                if ticket["updated_at"]:
                    st.caption(f"Last updated: {ticket['updated_at']}")

                st.write("**Troubleshooting History**")

                st.text(
                    ticket["troubleshooting"]
                    or "No troubleshooting steps recorded."
                )

                if ticket["resolution"]:
                    st.write("**Resolution:**")
                    st.write(ticket["resolution"])

                with st.expander("⚙️ Manage this ticket"):

                    st.write("**Update Ticket Status**")

                    status_options = [
                        "Open",
                        "In Progress",
                        "Resolved"
                    ]

                    current_status = ticket["status"]

                    selected_status = st.selectbox(
                        "Ticket Status",
                        status_options,
                        index=(
                            status_options.index(current_status)
                            if current_status in status_options
                            else 0
                        ),
                        key=f"status_{ticket['ticket_id']}"
                    )

                    if st.button(
                        "Update Status",
                        key=f"update_{ticket['ticket_id']}"
                    ):

                        try:

                            updated = ticket_manager.update_status(
                                customer_id,
                                ticket["ticket_id"],
                                selected_status
                            )

                            if updated:
                                st.success("Ticket status updated!")
                            else:
                                st.error("Ticket could not be found.")

                            st.rerun()

                        except Exception as e:
                            st.error(f"Error: {e}")

                    st.divider()

                    st.write("**Add Troubleshooting Step**")

                    with st.form(f"troubleshooting_{ticket['ticket_id']}"):

                        step = st.text_area(
                            "Describe the step taken",
                            key=f"step_{ticket['ticket_id']}"
                        )

                        add_step = st.form_submit_button(
                            "Save Troubleshooting Step"
                        )

                    if add_step:

                        if step.strip():

                            try:

                                updated = ticket_manager.add_troubleshooting(
                                    customer_id,
                                    ticket["ticket_id"],
                                    step.strip()
                                )

                                if updated:
                                    st.success("Troubleshooting step saved!")
                                else:
                                    st.error("Ticket could not be found.")

                                st.rerun()

                            except Exception as e:
                                st.error(f"Error: {e}")

                        else:
                            st.warning("Please enter a troubleshooting step.")

                    st.divider()

                    if ticket["status"] != "Resolved":

                        st.write("**Resolve Ticket**")

                        with st.form(f"resolve_{ticket['ticket_id']}"):

                            resolution = st.text_area(
                                "Enter the final resolution",
                                key=f"resolution_{ticket['ticket_id']}"
                            )

                            resolve_button = st.form_submit_button(
                                "Resolve Ticket"
                            )

                        if resolve_button:

                            if resolution.strip():

                                try:

                                    updated = ticket_manager.resolve_ticket(
                                        customer_id,
                                        ticket["ticket_id"],
                                        resolution.strip()
                                    )

                                    if updated:
                                        st.success("Ticket resolved successfully!")
                                    else:
                                        st.error("Ticket could not be found.")

                                    st.rerun()

                                except Exception as e:
                                    st.error(f"Error: {e}")

                            else:
                                st.warning("Please enter the final resolution.")

                    else:
                        st.success("This ticket is resolved.")

    except Exception as e:
        st.error(f"Could not load tickets: {e}")


# ---------------- ABOUT PAGE ----------------

elif page == "ℹ️ About Memora":

    st.markdown(
        '<div class="main-title">About Memora 🧠</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Intelligent customer support powered by long-term memory.'
        '</div>',
        unsafe_allow_html=True
    )

    st.write("")

    st.markdown("""
    <div style="
        background:linear-gradient(135deg,#F3E8FF,#FFFFFF);
        border:1px solid #E5D5FF;
        border-radius:18px;
        padding:24px;
        margin-bottom:20px;">
        <div style="font-size:24px;font-weight:800;color:#6D28D9;">
            🧠 MEMORA AI
        </div>
        <div style="font-size:15px;color:#594477;margin-top:10px;">
            A customer support agent that remembers.
            Customers should never have to explain the same problem twice.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("✨ Key Features")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        - 🧠 Customer-specific long-term memory
        - 🎫 Support ticket creation and tracking
        - 🔍 Previous support issue recall
        - 🛠️ Troubleshooting history
        """)

    with col2:
        st.markdown("""
        - ✏️ Memory editing and invalidation
        - 📋 Ticket status management
        - 🔒 Customer-specific information
        - 💬 Context-aware support
        """)

    st.divider()

    st.subheader("⚙️ Technology Stack")

    st.markdown("""
    - Python
    - Streamlit
    - Groq AI
    - Hindsight Long-Term Memory
    - SQLite Database
    """)

    st.divider()

    st.caption(
        f"Active customer: {st.session_state.customer_id}"
    )

    st.caption("Memora AI | Intelligent Customer Support")


