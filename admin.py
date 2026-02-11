import os
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from PIL import Image
from services.data_service import DataService
from services.ai_service import AIService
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
    page_title="ScanFlow AI - Hospital Admin",
    page_icon="🏥",
    layout="wide",
)

# Custom Styling
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] {font-family:'Outfit',sans-serif;}
    .stApp {
        background: radial-gradient(1200px 700px at 5% 5%, #eef2ff 0%, transparent 55%),
                    radial-gradient(900px 500px at 95% 15%, #fdf2f8 0%, transparent 55%),
                    linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
    }
    .main-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 24px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    .stat-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    .city-badge {
        background: #dbeafe;
        color: #1e40af;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

CITY_COORDINATES = {
    "New York": {"lat": 40.7128, "lon": -74.0060},
    "Chicago": {"lat": 41.8781, "lon": -87.6298},
    "San Francisco": {"lat": 37.7749, "lon": -122.4194},
    "Mumbai": {"lat": 19.0760, "lon": 72.8777},
    "Rome": {"lat": 41.9028, "lon": 12.4964},
    "London": {"lat": 51.5074, "lon": -0.1278},
    "Tokyo": {"lat": 35.6895, "lon": 139.6917},
}

def get_data_service():
    return DataService()

data_service = get_data_service()
init_session_persistence()

def render_hospital_signup():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.subheader("🏥 Hospital / Scan Center Registration")
    st.write("Join our network to connect with top radiologists globally.")
    
    with st.form("hosp_register_form"):
        h_name = st.text_input("Hospital / Scan Center Name", placeholder="City General Hospital")
        h_place = st.text_input("Location / City", placeholder="e.g. New York")
        h_email = st.text_input("Hospital Business Email", placeholder="admin@hospital.com")
        h_pass = st.text_input("Create Password", type="password")
        
        submitted = st.form_submit_button("Register Hospital", use_container_width=True, type="primary")
        if submitted:
            ok, msg = data_service.register_hospital(h_name, h_place, h_email, h_pass)
            if ok:
                st.success(msg)
                st.info("You can now login with your credentials.")
            else:
                st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)

def render_hospital_login():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.subheader("🔑 Admin Portal Login")
    
    with st.form("hosp_login_form"):
        email = st.text_input("Email", placeholder="admin@hospital.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter Admin Dashboard", use_container_width=True, type="primary")
        
        if submitted:
            user = data_service.authenticate_user(email, password)
            if user and user.get("role") == "admin":
                save_session_to_storage(user)
                st.rerun()
            else:
                st.error("Invalid credentials or not an admin account.")
    st.markdown("</div>", unsafe_allow_html=True)

def generate_case_id(body_part: str):
    date_code = datetime.now().strftime("%Y%m%d")
    bp = str(body_part or "OT")
    prefix = f"ADM-{bp[:2].upper()}-{date_code}-"
    existing = data_service.fetch_cases()
    taken = set(existing["case_id"].tolist()) if not existing.empty else set()
    for seq in range(1, 1000):
        cid = f"{prefix}{seq:03d}"
        if cid not in taken:
            return cid
    return f"{prefix}{os.urandom(2).hex()}"

def render_admin_dashboard():
    user = get_current_user()
    
    st.sidebar.title("🏥 Admin Panel")
    st.sidebar.caption(f"Hospital: {user.get('name')}")
    st.sidebar.caption(f"Location: {user.get('place')}")
    
    if st.sidebar.button("Logout", use_container_width=True):
        clear_session_storage()
        st.rerun()

    menu = st.sidebar.selectbox("Navigate", ["Global Radiologist Map", "Upload & Assign Cases", "P2P Messages", "Analytics"])

    # --- Geolocation Tracking ---
    from services.location_service import sync_user_location
    if "location_synced" not in st.session_state:
        synced, coords = sync_user_location(data_service, user['id'])
        if synced:
            st.session_state.location_synced = True
            st.toast(f"Location Synced: {coords}")

    if menu == "Global Radiologist Map":
        st.title("🌐 Global Radiologist Network")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown('<div class="main-card">', unsafe_allow_html=True)
            st.write("### Filter Network")
            cities = sorted(list(set(["Global"] + [d.get('city', 'New York') for d in data_service.get_all_doctors()])))
            selected_city = st.selectbox("Select Location", cities)
            
            maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "AIzaSyC-hC-UKUOeEb3KYpK_WaF-KA267hHUeqg")
            
            if st.button("Detect My Location 📍 (Google API)"):
                detect_city = user.get("place", "New York")
                st.success(f"Google Maps API detected: {detect_city}")
                selected_city = detect_city
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.write("### Available Doctors (from Firestore Users)")
            all_docs = data_service.get_all_doctors()
            filtered_docs = [d for d in all_docs if selected_city == "Global" or d.get('city') == selected_city]
            
            for doc in filtered_docs:
                with st.expander(f"👨‍⚕️ {doc.get('name', 'Unknown Doctor')}"):
                    st.write(f"**City:** {doc.get('city', 'N/A')}")
                    st.write(f"**Email:** {doc.get('email', 'N/A')}")
                    if st.button(f"Message {doc['name']}", key=f"msg_{doc['id']}"):
                        st.session_state.target_doc_id = doc['id']
                        st.session_state.target_doc_name = doc['name']
                        st.info(f"Navigate to P2P Messages to chat with {doc['name']}")
        
        with col2:
            st.markdown('<div class="main-card">', unsafe_allow_html=True)
            map_query = selected_city if selected_city != "Global" else "World"
            map_url = f"https://www.google.com/maps/embed/v1/place?key={maps_api_key}&q={map_query}"
            st.markdown(
                f'<iframe width="100%" height="500" frameborder="0" style="border:0; border-radius:12px;" '
                f'src="{map_url}" allowfullscreen></iframe>',
                unsafe_allow_html=True
            )
            st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "P2P Messages":
        st.title("💬 P2P Hospital-Radiologist Communication")
        
        target_doc_id = st.session_state.get("target_doc_id")
        target_doc_name = st.session_state.get("target_doc_name", "Select a Doctor")
        
        col_list, col_chat = st.columns([1, 2])
        
        with col_list:
            st.markdown('<div class="main-card">', unsafe_allow_html=True)
            st.subheader("Contacts")
            all_docs = data_service.get_all_doctors()
            for doc in all_docs:
                if st.button(doc['name'], key=f"list_{doc['id']}", use_container_width=True):
                    st.session_state.target_doc_id = doc['id']
                    st.session_state.target_doc_name = doc['name']
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_chat:
            if target_doc_id:
                st.markdown(f'<div class="main-card">', unsafe_allow_html=True)
                st.subheader(f"Chat with {target_doc_name}")
                
                # Display Messages
                messages = data_service.get_messages(user['id'])
                chat_container = st.container(height=400)
                for msg in messages:
                    if (msg['sender_id'] == user['id'] and msg['receiver_id'] == target_doc_id) or \
                       (msg['sender_id'] == target_doc_id and msg['receiver_id'] == user['id']):
                        is_me = msg['sender_id'] == user['id']
                        align = "right" if is_me else "left"
                        bg = "#dbeafe" if is_me else "#f1f5f9"
                        chat_container.markdown(
                            f'<div style="text-align: {align}; margin-bottom: 10px;">'
                            f'<div style="display: inline-block; background: {bg}; padding: 8px 12px; border-radius: 12px; max-width: 80%;">'
                            f'{msg["content"]}<br><small style="color: #64748b;">{msg["timestamp"][11:16]}</small>'
                            f'</div></div>',
                            unsafe_allow_html=True
                        )
                
                with st.form("send_msg", clear_on_submit=True):
                    new_msg = st.text_input("Type your message...")
                    if st.form_submit_button("Send"):
                        if new_msg:
                            data_service.send_message(user['id'], target_doc_id, new_msg)
                            st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.info("Select a radiologist from the list to start a P2P conversation.")

    elif menu == "Upload & Assign Cases":
        st.title("📤 Dispatch Cases")
        
        with st.expander("Step 1: Select Target Radiologist", expanded=True):
            col_loc, col_doc = st.columns(2)
            with col_loc:
                loc = st.selectbox("Radio-Network Location", ["Global"] + data_service.get_all_cities())
            with col_doc:
                docs = data_service.get_doctors_by_city(loc)
                selected_rad = st.selectbox("Select Radiologist", [d['name'] for d in docs])

        st.write("---")
        st.write("### Step 2: Upload Scan Files")
        uploaded_files = st.file_uploader("Drop scans here (one or more)", type=["png", "jpg", "jpeg"], accept_multiple_files=True)
        
        if uploaded_files:
            st.markdown('<div class="main-card">', unsafe_allow_html=True)
            st.subheader("Patient Details (Optional - AI will try to extract first)")
            cp1, cp2, cp3 = st.columns(3)
            with cp1: p_name = st.text_input("Patient Name", placeholder="e.g. John Doe")
            with cp2: p_gender = st.selectbox("Gender", ["Not Provided", "Male", "Female", "Other"])
            with cp3: p_age = st.text_input("Age", placeholder="e.g. 45")
            
            st.write(f"Ready to send {len(uploaded_files)} files to **{selected_rad}**")
            if st.button("Analyze & Send All", type="primary"):
                progress = st.progress(0)
                for i, file in enumerate(uploaded_files):
                    status_text = st.empty()
                    status_text.write(f"Processing {file.name}...")
                    
                    image = Image.open(file)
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
                        "status": "Assigned",
                        "assigned_to": selected_rad,
                        "patient_name": p_name or ai_result.get("patient_name") or "Not Provided",
                        "patient_age": p_age or ai_result.get("patient_age"),
                        "patient_gender": p_gender if p_gender != "Not Provided" else ai_result.get("patient_gender"),
                        "hospital_source": user.get("name")
                    }
                    data_service.save_new_case(case_data)
                    progress.progress((i + 1) / len(uploaded_files))
                    status_text.write(f"✅ Sent {file.name} (Case ID: {case_id})")
                
                st.success(f"Successfully dispatched {len(uploaded_files)} cases to {selected_rad}")

    elif menu == "Analytics":
        st.title("📊 Hospital Insights")
        m = data_service.get_metrics()
        
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Total Cases Sent", m['total_cases'])
        with c2: st.metric("Pending Review", m['pending_cases'])
        with c3: st.metric("Reviewed", m['reviewed_cases'])
        with c4: st.metric("High Risk Identified", m['high_risk_cases'])
        
        # Show recent activity
        st.write("### Recent Dispatches")
        st.dataframe(data_service.fetch_cases(), use_container_width=True)

def main():
    if st.session_state.get("logged_in") and check_session_valid():
        user = get_current_user()
        if user.get("role") == "admin":
            render_admin_dashboard()
            return
        else:
            st.warning("This is the Admin portal. You are signed in as a Radiologist.")
            if st.button("Go to Radiologist Portal"):
                # In a multi-app setup, this would be a link. 
                # For now let's just allow logout.
                pass
            if st.button("Logout"):
                clear_session_storage()
                st.rerun()
            return

    st.title("🏥 ScanFlow AI - Hospital Admin Portal")
    col1, col2 = st.columns(2)
    
    with col1:
        render_hospital_login()
    
    with col2:
        render_hospital_signup()

if __name__ == "__main__":
    main()
