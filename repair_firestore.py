import firebase_admin
from firebase_admin import credentials, firestore
import os

def repair_roles():
    cred_path = "serviceAccountKey.json"
    if not os.path.exists(cred_path):
        print("Credentials not found.")
        return

    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)

    db = firestore.client()

    # 1. Update Users (Radiologists)
    users = db.collection("users").get()
    for doc in users:
        u = doc.to_dict()
        if "role" not in u:
            print(f"Updating user {u.get('email')} -> role: radiologist")
            db.collection("users").document(doc.id).update({"role": "radiologist"})

    # 2. Update Hospitals
    hosps = db.collection("hospitals").get()
    for doc in hosps:
        h = doc.to_dict()
        if "role" not in h:
            print(f"Updating hospital {h.get('email')} -> role: admin")
            db.collection("hospitals").document(doc.id).update({"role": "admin"})

    print("Role repair complete.")

if __name__ == "__main__":
    repair_roles()
