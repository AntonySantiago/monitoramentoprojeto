
import firebase_admin
from firebase_admin import credentials, firestore

credencial = credentials.Certificate("firebase_credentials.json")

if not firebase_admin._apps:
    firebase_admin.initialize_app(credencial)

db = firestore.client()
