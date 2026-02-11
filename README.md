# ScanFlow AI - Radiology Workflow MVP

**ScanFlow AI** is a radiologist-facing assistive application designed to prioritize Chest X-ray cases and reduce turnaround time.

## 🚀 Features
- **Intelligent Worklist**: Prioritizes cases based on AI confidence and urgency.
- **Visual Assistance**: Highlights Regions of Interest (ROI) to guide radiologist attention.
- **Mock AI Mode**: Runs without a backend for demonstration purposes.
- **Supabase Integration**: Ready for production data persistence.

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.8+
- [Optional] Supabase account (for live database)

### Installation
1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run the Application**:
    ```bash
    streamlit run app.py
    ```

## 🗄️ Database Setup (Optional)
To use a real Supabase backend instead of the mock data:
1.  Create a new project in Supabase.
2.  Run the contents of `setup_database.sql` in the Supabase SQL Editor.
3.  Set your environment variables (or create `.streamlit/secrets.toml`):
    ```toml
    [env]
    SUPABASE_URL = "your_project_url"
    SUPABASE_KEY = "your_service_role_key"
    ```

## 📁 Project Structure
- `app.py`: Main application entry point.
- `components/`: UI components (Worklist, Review Panel, Metrics).
- `services/`: Backend services for Data and AI simulation.
- `assets/`: Image resources.

## ⚠️ Disclaimer
This is a **workflow assistance tool** and is NOT a diagnostic device. Final interpretation must be performed by a qualified radiologist.
