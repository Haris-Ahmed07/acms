"""
Firestore Service Module

This module provides functions to interact with Google Firestore database.
It handles operations like saving sensor data, looking up users,
and checking that users exist.
"""

from firebase.firebase_config import get_db
from firebase_admin import firestore

def get_username_by_user_id(user_id):
    """
    Fetches username from Firestore users collection using user ID.
    
    Args:
        user_id (str): The unique identifier of the user.
        
    Returns:
        str or None: The username if found, otherwise None.
        
    Raises:
        Exception: If there's an error accessing Firestore.
    """
    try:
        db = get_db()
        users_ref = db.collection('users')
        # Query for the user document matching the provided user_id
        query = users_ref.where('id', '==', user_id).limit(1)
        docs = query.stream()

        # Return the username if found
        for doc in docs:
            user_data = doc.to_dict()
            return user_data.get('username')

        return None
    except Exception as e:
        print(f"❌ Error fetching username from userId: {e}")
        raise

def username_exists(username):
    """Returns True if a users document has this username. Raises on a Firestore error."""
    docs = get_db().collection('users').where('username', '==', username).limit(1).stream()
    return next(iter(docs), None) is not None


def send_data_to_firestore(data_obj, username):
    """
    Saves sensor data to the user's personal Firestore collection.
    
    The collection name follows the pattern: {username}_sensor_data
    
    Args:
        data_obj: A Data object containing sensor data with a to_dict() method.
        username (str): The owner of the data, already looked up from data_obj.userId.
    
    Returns:
        str: The Firestore document ID of the created record.
        
    Raises:
        Exception: If there is an error saving to Firestore.
    """
    try:
        db = get_db()
        collection_name = f"{username}_sensor_data"

        # Create a new document in the user's collection
        doc_ref = db.collection(collection_name).document()
        # received_at is a native server timestamp: it sorts correctly, unlike the legacy string field
        doc_ref.set({**data_obj.to_dict(), 'received_at': firestore.SERVER_TIMESTAMP})

        print(f"✅ Data saved to Firestore in collection {collection_name} with ID: {doc_ref.id}")
        return doc_ref.id
    except Exception as e:
        print(f"❌ Error saving data to Firestore: {e}")
        raise
