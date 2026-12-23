"""
Firebase Configuration Module

This module handles the initialization and configuration of Firebase Admin SDK.
It manages the Firebase app lifecycle, including setup and teardown,
and provides access to the Firestore database client.
"""

import firebase_admin
from firebase_admin import credentials, firestore
import os
import base64
import tempfile
import atexit

# Global variables to manage Firebase initialization state
_firebase_initialized = False  # Tracks if Firebase has been initialized
_temp_file_path = None  # Stores path to temporary credentials file

def initialize_firebase():
    """
    Initialize the Firebase Admin SDK with credentials from environment variables.
    
    This function:
    1. Checks if Firebase is already initialized
    2. Decodes the base64-encoded Firebase credentials from environment variables
    3. Creates a temporary credentials file
    4. Initializes the Firebase Admin SDK
    
    Raises:
        ValueError: If FIREBASE_CREDENTIALS environment variable is not set
        Exception: For any errors during Firebase initialization
    """
    global _firebase_initialized, _temp_file_path
    
    # Only initialize if not already done
    if not firebase_admin._apps and not _firebase_initialized:
        try:
            # Get base64-encoded credentials from environment
            firebase_credentials_encoded = os.getenv("FIREBASE_CREDENTIALS")
            if not firebase_credentials_encoded:
                raise ValueError("❌ Firebase credentials not found in environment variables")
            
            # Decode and write credentials to a temporary file
            firebase_credentials_json = base64.b64decode(firebase_credentials_encoded).decode("utf-8")
            
            with tempfile.NamedTemporaryFile(delete=False, mode="w", suffix=".json") as temp_file:
                temp_file.write(firebase_credentials_json)
                _temp_file_path = temp_file.name
            
            # Initialize Firebase with the temporary credentials
            cred = credentials.Certificate(_temp_file_path)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            print("✅ Firebase initialized successfully")
        except Exception as e:
            print(f"❌ Error initializing Firebase: {e}")
            raise
    else:
        print("⚠️ Firebase already initialized, skipping re-initialization.")

def shutdown_firestore():
    """
    Clean up Firebase resources and remove temporary files on application shutdown.
    
    This function is automatically called when the application exits.
    It deletes the Firebase app instance and removes the temporary credentials file.
    """
    global _temp_file_path
    
    print("🛑 Shutting down Firestore client properly...")
    
    # Delete the Firebase app instance if it exists
    if firebase_admin._apps:
        try:
            firebase_admin.delete_app(firebase_admin.get_app())
            print("✅ Firebase app deleted successfully")
        except Exception as e:
            print(f"❌ Error deleting Firebase app: {e}")
    
    # Clean up the temporary credentials file
    if _temp_file_path and os.path.exists(_temp_file_path):
        try:
            os.unlink(_temp_file_path)
            print(f"✅ Temporary credential file deleted: {_temp_file_path}")
        except Exception as e:
            print(f"❌ Error deleting temporary credential file: {e}")

# Register the shutdown function to run on program exit
atexit.register(shutdown_firestore)

def get_db():
    """
    Get a Firestore database client instance.
    
    Returns:
        firestore.Client: An initialized Firestore client.
        
    Note:
        Initializes Firebase if it hasn't been initialized yet.
    """
    if not firebase_admin._apps:
        initialize_firebase()  
    return firestore.client()
