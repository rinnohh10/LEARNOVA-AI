from pathlib import Path

import streamlit as st

from chatbot import CollegeChatbot, DataLoadError
from admin import render_admin_dashboard
from enquiry_database import EnquiryError, initialize_database, save_enquiry
from instagram_integration import (
    build_enquiry_message,
    validate_instagram_profile_url,
)


st.set_page_config(
    page_title="Learnova Education Consultancy",
    page_icon=":material/school:",
    layout="wide",
)

PROJECT_FOLDER = Path(__file__).resolve().parent
DATA_FOLDER = PROJECT_FOLDER / "data"
LOGO_FILE = PROJECT_FOLDER / "assets" / "college_logo.png"
CATEGORIES = [
    "Computer field",
    "Commerce field",
    "Science and healthcare field",
]
SUGGESTIONS = [
    "What can I study after Plus Two?",
    "What are the best courses for commerce students?",
    "How do I apply to Acharya?",
    "What careers can I pursue after BCA?",
]


def load_chatbot() -> CollegeChatbot:
    return CollegeChatbot.from_data_folder(DATA_FOLDER)


@st.dialog("Contact Learnova Education Consultancy")
def show_contact_dialog(contact: dict) -> None:
    st.write(f"**Phone:** {contact['phone']}")
    st.write(f"**WhatsApp:** {contact['whatsapp']}")
    st.write(f"**Email:** {contact['email']}")
    st.write(f"**Location:** {contact['location']}")
    st.write(f"**Website:** {contact['website']}")
    st.caption(contact["source_note"])


try:
    chatbot = load_chatbot()
    initialize_database()
except (DataLoadError, EnquiryError) as error:
    st.error(str(error), icon=":material/error:")
    st.stop()

contact = chatbot.contact
st.session_state.setdefault(
    "messages",
    [
        {
            "role": "assistant",
            "content": (
                "Hi! I can help you explore courses after Plus Two, compare study "
                "options, and find verified Acharya admission information. "
                "What would you like to explore?"
            ),
        }
    ],
)
st.session_state.setdefault("selected_category", CATEGORIES[0])

with st.container(horizontal=True, vertical_alignment="center"):
    if LOGO_FILE.is_file():
        st.image(
            LOGO_FILE,
            alt="Learnova Education Consultancy logo",
            width=140,
        )
    with st.container():
        st.title("Learnova Education Consultancy", icon=":material/school:")
        st.caption("Clear, practical guidance for your next study decision.")

with st.container(horizontal=True, vertical_alignment="center"):
    st.badge("Free study guidance", icon=":material/check_circle:", color="green")
    st.badge("No API key required", icon=":material/bolt:", color="blue")
    st.caption(
        "Acharya information is clearly separated from Learnova's course guidance."
    )

with st.container(horizontal=True, vertical_alignment="center"):
    st.link_button(
        "Call Learnova",
        f"tel:{contact['phone'].replace(' ', '').replace('-', '')}",
        icon=":material/call:",
    )
    if st.button("WhatsApp enquiry", icon=":material/chat:"):
        if contact["whatsapp"].startswith("YOUR_"):
            st.warning(
                "WhatsApp is not configured yet. Add your verified number in "
                "data/contact.json."
            )
        else:
            st.markdown(
                f"[Open WhatsApp](https://wa.me/"
                f"{''.join(char for char in contact['whatsapp'] if char.isdigit())})"
            )
    if st.button("Contact Learnova", icon=":material/contact_support:"):
        show_contact_dialog(contact)
    st.link_button(
        "Acharya admission enquiry",
        chatbot.college["admissions"]["portal"],
        icon=":material/school:",
    )

chat_tab, courses_tab, admissions_tab, enquiry_tab, contact_tab, admin_tab = st.tabs(
    [
        ":material/chat: Chat",
        ":material/menu_book: Courses",
        ":material/school: Admissions",
        ":material/edit_note: Enquiry",
        ":material/contact_support: Contact",
        ":material/admin_panel_settings: Admin",
    ]
)

with chat_tab:
    st.subheader("Let’s find your next step", icon=":material/forum:")
    st.caption(
        "Ask about courses, eligibility, careers, or Acharya admissions. "
        "You can also start with a popular question."
    )
    if len(st.session_state.messages) == 1:
        selected_question = st.pills(
            "Popular questions",
            SUGGESTIONS,
            key="chat_suggestion",
            label_visibility="collapsed",
        )
    else:
        selected_question = None

    for message in st.session_state.messages:
        with st.chat_message(
            message["role"],
            avatar=":material/school:" if message["role"] == "assistant" else None,
        ):
            st.markdown(message["content"])

    typed_question = st.chat_input(
        "Ask about courses, eligibility, careers, or admissions",
        key="student_question",
    )
    prompt = typed_question or selected_question
    if prompt:
        prompt = prompt.strip()
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.messages.append(
                {"role": "assistant", "content": chatbot.get_answer(prompt)}
            )
            st.rerun()

with courses_tab:
    st.subheader("Explore courses after Plus Two")
    st.write(
        "Choose a field to explore course ideas. Acharya availability and official "
        "course names are shown on each course card."
    )
    selected_category = st.segmented_control(
        "Course category",
        options=CATEGORIES,
        key="selected_category",
        selection_mode="single",
        label_visibility="collapsed",
    )
    if selected_category:
        category = next(
            item
            for item in chatbot.categories
            if item["name"] == selected_category
        )
        for course in category["courses"]:
            with st.container(border=True):
                st.markdown(f"### {course['name']}")
                st.write(course["overview"])
                st.markdown(f"**Course length:** {course['duration']}")
                st.markdown(f"**Eligibility:** {course['eligibility']}")
                st.markdown(f"**Possible career directions:** {', '.join(course['careers'])}")
                st.caption(f"Acharya: {course['acharya_status']}")
                st.link_button(
                    "View official course source",
                    course["source"],
                    icon=":material/open_in_new:",
                )
    st.caption(chatbot.guidance_note)

with admissions_tab:
    college = chatbot.college
    admissions = college["admissions"]
    st.subheader("Acharya College admission information")
    st.write(college["description"])
    st.markdown(f"**Campus location:** {college['address']}")
    st.markdown("**General admission steps**")
    for number, step in enumerate(admissions["procedure"], start=1):
        st.markdown(f"{number}. {step}")
    st.markdown(f"**Dates:** {admissions['dates']}")
    st.markdown(f"**Fees:** {college['fees']}")
    st.markdown(f"**Scholarships:** {college['scholarships']}")
    st.markdown(f"**Hostel:** {college['hostel']}")
    st.markdown(f"**Placements:** {college['placements']}")
    with st.container(horizontal=True):
        st.link_button(
            "View official admissions source",
            admissions["portal"],
            icon=":material/open_in_new:",
        )
        st.link_button(
            "View official programs source",
            college["official_programs_page"],
            icon=":material/menu_book:",
        )
    st.caption(college["source_note"])
    st.markdown("#### Official sources and verification")
    verified_date = college["last_verified_at"] or "not recorded"
    st.caption(
        f"Verification status: {college['verification_status']}. "
        f"Last verification date: {verified_date}."
    )
    for source_name, source_url in college["sources"].items():
        if source_url:
            st.link_button(
                f"View official source: {source_name.replace('_', ' ')}",
                source_url,
                icon=":material/open_in_new:",
            )
        else:
            st.caption(
                f"{source_name.replace('_', ' ').title()}: no verified source added."
            )

with enquiry_tab:
    st.subheader("Student admission enquiry")
    st.write(
        "Share your preferences so Learnova can guide you. Your details are private "
        "and are not shown to other students."
    )
    st.info(
        "Privacy notice: Learnova stores your contact details and course preferences "
        "in a local database so the admission team can respond. Submit only if you "
        "agree to this use. An administrator can view these details."
    )
    course_names = [
        course["name"]
        for category in chatbot.categories
        for course in category["courses"]
    ]
    with st.form("student_enquiry_form"):
        student_name = st.text_input("Student name", max_chars=120)
        phone_number = st.text_input("Phone number", max_chars=40)
        student_email = st.text_input("Email address", max_chars=254)
        preferred_state = st.text_input("Preferred state")
        preferred_city = st.text_input("Preferred city")
        interested_course = st.selectbox("Interested course", course_names)
        preferred_college = st.selectbox(
            "Preferred college",
            ["I need help choosing", "Acharya College"],
        )
        annual_budget = st.number_input(
            "Annual budget in rupees",
            min_value=0,
            step=50000,
        )
        hostel_requirement = st.selectbox(
            "Do you need a hostel?",
            ["No preference", "Yes", "No"],
        )
        communication_method = st.selectbox(
            "Preferred way for Learnova to contact you",
            ["Phone call", "Email", "WhatsApp"],
        )
        student_question = st.text_area(
            "What would you like help with? (optional)",
            max_chars=2000,
        )
        consent_given = st.checkbox(
            "I agree that Learnova may use these details to respond to my enquiry."
        )
        enquiry_submitted = st.form_submit_button(
            "Submit enquiry",
            icon=":material/send:",
        )

    if enquiry_submitted:
        enquiry = {
            "student_name": student_name,
            "phone": phone_number,
            "email": student_email,
            "preferred_state": preferred_state,
            "preferred_city": preferred_city,
            "interested_course": interested_course,
            "preferred_college": preferred_college,
            "annual_budget_inr": annual_budget,
            "hostel_requirement": hostel_requirement,
            "communication_method": communication_method,
            "student_question": student_question,
            "consent_given": consent_given,
        }
        try:
            save_enquiry(enquiry)
            st.session_state["latest_enquiry_course"] = interested_course
            st.session_state["latest_enquiry_question"] = student_question
            st.session_state["latest_enquiry_college"] = preferred_college
            st.success(
                "Thank you for contacting Learnova Education Consultancy. "
                "Our admission team will contact you soon."
            )
        except EnquiryError as error:
            st.error(str(error))

    if st.session_state.get("latest_enquiry_course"):
        st.markdown("#### Contact Learnova on Instagram")
        st.write(
            "Review this message before opening Learnova's profile. Nothing is sent "
            "automatically; you choose whether to contact us."
        )
        message_draft = build_enquiry_message(
            st.session_state["latest_enquiry_course"],
            st.session_state.get("latest_enquiry_question", ""),
            st.session_state.get("latest_enquiry_college", ""),
        )
        st.text_area(
            "Instagram message draft",
            value=message_draft,
            height=150,
            disabled=True,
        )
        instagram_url = validate_instagram_profile_url(
            contact.get("instagram_profile")
        )
        if instagram_url:
            st.link_button(
                "Open Learnova on Instagram",
                instagram_url,
                icon=":material/photo_camera:",
            )
        else:
            st.info(
                "Instagram is not configured. Add Learnova's official profile URL "
                "to data/contact.json after verifying it."
            )

with contact_tab:
    st.subheader("Contact Learnova")
    st.write(
        "Talk with Learnova about course options and admission guidance. "
        "Details shown here were provided by Learnova or remain clearly marked placeholders."
    )
    with st.container(border=True):
        st.markdown(f"**Phone:** {contact['phone']}")
        st.markdown(f"**WhatsApp:** {contact['whatsapp']}")
        st.markdown(f"**Email:** {contact['email']}")
        st.markdown(f"**Location:** {contact['location']}")
        st.markdown(f"**Website:** {contact['website']}")
        st.caption(contact["source_note"])
    st.link_button(
        "Call Learnova now",
        f"tel:{contact['phone'].replace(' ', '').replace('-', '')}",
        icon=":material/call:",
    )

with admin_tab:
    render_admin_dashboard()
