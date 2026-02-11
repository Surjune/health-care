import os
from datetime import datetime

import streamlit as st

from components.history import render_history
from components.landing import render_landing_page
from components.metrics import render_metrics
from components.review_panel import render_review_panel
from components.upload import render_upload
from components.worklist import render_worklist
from services.ai_service import AIService
from services.data_service import DataService
from services.firebase_service import FirebaseService
from services.session_manager import (
    check_session_valid,
    clear_session_storage,
    get_current_user,
    init_session_persistence,
    save_session_to_storage,
)

# Initialize Firebase
FirebaseService.initialize()


st.set_page_config(
    page_title="ScanFlow AI",
    page_icon="SI",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] {font-family:'Outfit',sans-serif;}
    .stApp{
      background: radial-gradient(1200px 700px at 5% 5%, #fdebd3 0%, transparent 55%),
                  radial-gradient(900px 500px at 95% 15%, #dbeafe 0%, transparent 55%),
                  linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
    }
    [data-testid="stSidebar"]{
      border-right:1px solid #dde5f2; background:linear-gradient(180deg,#fff,#f8fbff);
    }
    .stButton > button{border-radius:12px; transition:all .2s ease;}
    .stButton > button:hover{transform:translateY(-1px);}
    </style>
    """,
    unsafe_allow_html=True,
)


def get_data_service():
    return DataService()


data_service = get_data_service()
init_session_persistence()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "selected_case_id" not in st.session_state:
    st.session_state.selected_case_id = None


def _safe_name_from_body_part(body_part: str) -> str:
    bp = (body_part or "OT").upper()
    if "CHEST" in bp or "LUNG" in bp:
        return "CH"
    if "BRAIN" in bp or "HEAD" in bp:
        return "BR"
    if "ABDOMEN" in bp:
        return "AB"
    if "SPINE" in bp:
        return "SP"
    if "PELVIS" in bp:
        return "PL"
    return "OT"


def generate_case_id(body_part: str):
    date_code = datetime.now().strftime("%Y%m%d")
    region = _safe_name_from_body_part(body_part)
    prefix = f"LX-{region}-{date_code}-"
    existing = data_service.fetch_cases()
    taken = set(existing["case_id"].tolist()) if not existing.empty else set()
    for seq in range(1, 1000):
        cid = f"{prefix}{seq:03d}"
        if cid not in taken:
            return cid
    raise RuntimeError("Unable to allocate case ID.")


def handle_upload(uploaded_file, image, p_name=None, p_age=None, p_gender=None):
    with st.spinner("Analyzing scan..."):
        ai_result = AIService.analyze_image(image)

    case_id = generate_case_id(ai_result.get("body_part", "Other"))

    if not os.path.exists("assets"):
        os.makedirs("assets")
    image_path = os.path.join("assets", f"{case_id}.png")
    image.save(image_path)

    case_data = {
        "case_id": case_id,
        "timestamp": datetime.now().isoformat(),
        "priority": ai_result["abnormality_level"],
        "abnormality_level": ai_result["abnormality_level"],
        "confidence_score": ai_result["confidence"],
        "image_quality": ai_result.get("quality", "Fair"),
        "body_part": ai_result.get("body_part", "Unknown"),
        "causes": ai_result.get("causes", []),
        "image_path": image_path,
        "ai_finding": ai_result.get("finding", ""),
        "full_report": ai_result.get("full_report", ""),
        "roi_hint": ai_result.get("roi"),
        "status": "Pending",
        "feedback": None,
        "patient_name": p_name or ai_result.get("patient_name") or "Not Provided",
        "patient_age": p_age or ai_result.get("patient_age"),
        "patient_gender": p_gender or ai_result.get("patient_gender"),
    }
    success = data_service.save_new_case(case_data)
    return success, case_id, ai_result


def handle_case_action(case_id, action, report_text=None):
    status = "Reviewed" if action == "Report Sent" else "Deferred"
    feedback = report_text if action == "Report Sent" else None
    if data_service.update_case_status(case_id, status, feedback):
        st.success(f"Case {case_id} updated: {status}")
        st.session_state.selected_case_id = None
        st.rerun()
    st.error("Unable to update case.")


def handle_review_click(case_id):
    st.session_state.selected_case_id = case_id


def main():
    if st.session_state.logged_in and not check_session_valid():
        clear_session_storage()
        st.warning("Session expired. Please sign in again.")
        st.rerun()

    if not st.session_state.logged_in:
        render_landing_page(data_service)
        return

    user = get_current_user() or {}
    
    if user.get("role") != "radiologist":
        st.warning("Access Denied: You are signed in as an Admin. Use the Admin Portal instead.")
        if st.sidebar.button("Logout"):
            clear_session_storage()
            st.rerun()
        st.stop()
    
    # --- Geolocation Tracking ---
    from services.location_service import sync_user_location
    if "location_synced" not in st.session_state:
        synced, coords = sync_user_location(data_service, user.get('id'))
        if synced:
            st.session_state.location_synced = True
            st.toast(f"Location Synced: {coords}")

    with st.sidebar:
        st.title("ScanFlow AI")
        st.caption(f"Signed in as: {user.get('name', 'User')} ({user.get('email', '-')})")
        
        # Determine available navigation options
        nav_options = ["Dashboard", "Received Scans", "P2P Messages", "Upload Scan", "History", "Impact Metrics"]
        nav = st.radio("Navigate", nav_options)
        
        if st.button("Logout", use_container_width=True):
            clear_session_storage()
            st.rerun()

    cases = data_service.fetch_cases()
    user_name = user.get("name")
    user_id = user.get("id")

    if st.session_state.selected_case_id:
        case_data = data_service.get_case_by_id(st.session_state.selected_case_id)
        if case_data:
            if st.button("Back to Dashboard"):
                st.session_state.selected_case_id = None
                st.rerun()
            render_review_panel(case_data, handle_case_action)
            return
        st.session_state.selected_case_id = None

    if nav == "Dashboard":
        render_worklist(cases, handle_review_click)
    elif nav == "Received Scans":
        st.header("📥 Received from Hospital/Admin")
        st.write("These cases were assigned specifically to you for review.")
        
        if not cases.empty:
            received_cases = cases[cases["assigned_to"] == user_name]
            if received_cases.empty:
                st.info("No cases have been assigned to you by an admin yet.")
            else:
                priority_map = {"High": 0, "Normal": 1, "Low": 2}
                received_cases["priority_val"] = received_cases["abnormality_level"].map(lambda x: priority_map.get(x, 3))
                received_cases = received_cases.sort_values("priority_val")
                render_worklist(received_cases, handle_review_click)
        else:
            st.info("No cases found in database.")

    elif nav == "P2P Messages":
        st.title("💬 P2P Messages with Hospitals")
        
        # Radiologist can see all messages involving them
        messages = data_service.get_messages(user_id)
        
        # Build a list of hospitals they've communicated with
        all_hospitals = [msg['sender_id'] if msg['receiver_id'] == user_id else msg['receiver_id'] for msg in messages]
        unique_hospitals = list(set(all_hospitals))
        
        col_list, col_chat = st.columns([1, 2])
        
        with col_list:
            st.subheader("Hospitals & Admins")
            selected_hosp = None
            for h_id in unique_hospitals:
                # In a real app, we'd fetch the name. For now using ID or a mock
                if st.button(f"Admin ({h_id[:5]})", key=f"chat_{h_id}", use_container_width=True):
                    st.session_state.active_chat_id = h_id
                    st.rerun()
            
            if not unique_hospitals:
                st.info("No active conversations.")
        
        with col_chat:
            active_chat_id = st.session_state.get("active_chat_id")
            if active_chat_id:
                st.subheader(f"Conversation with Admin")
                chat_container = st.container(height=400)
                for msg in messages:
                    if (msg['sender_id'] == user_id and msg['receiver_id'] == active_chat_id) or \
                       (msg['sender_id'] == active_chat_id and msg['receiver_id'] == user_id):
                        is_me = msg['sender_id'] == user_id
                        align = "right" if is_me else "left"
                        bg = "#dbeafe" if is_me else "#f1f5f9"
                        chat_container.markdown(
                            f'<div style="text-align: {align}; margin-bottom: 10px;">'
                            f'<div style="display: inline-block; background: {bg}; padding: 8px 12px; border-radius: 12px; max-width: 80%;">'
                            f'{msg["content"]}<br><small style="color: #64748b;">{msg["timestamp"][11:16]}</small>'
                            f'</div></div>',
                            unsafe_allow_html=True
                        )
                
                with st.form("rad_send_msg", clear_on_submit=True):
                    new_msg = st.text_input("Reply...")
                    if st.form_submit_button("Send"):
                        if new_msg:
                            data_service.send_message(user_id, active_chat_id, new_msg)
                            st.rerun()
            else:
                st.info("Select a contact to view messages.")
            
    elif nav == "Upload Scan":
        render_upload(handle_upload)
    elif nav == "History":
        render_history(cases, data_service)
    elif nav == "Impact Metrics":
        render_metrics(data_service.get_metrics())


if __name__ == "__main__":
    main()
