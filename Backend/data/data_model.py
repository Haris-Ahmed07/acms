"""
Data Model Module

This module defines the data structures used throughout the application,
including the Data class for sensor data.
"""

from datetime import datetime
from typing import Union, Dict, Any, List


class Data:
    """
    Represents sensor data collected from the wearable device.
    
    This class encapsulates the health and movement data received from the
    user's device, providing methods for easy conversion to dictionary format.
    """

    def __init__(self, userId: str, heartRate: float, accelerometer: Union[dict, list], 
                 timestamp: str = None):
        """
        Initialize a new Data instance with sensor readings.
        
        Args:
            userId (str): Unique identifier for the user.
            heartRate (float): Heart rate measurement in BPM (beats per minute).
            accelerometer (Union[dict, list]): Accelerometer data as a dictionary with 
                                            'x', 'y', 'z' keys or as a list [x, y, z].
            timestamp (str, optional): ISO format timestamp. If not provided, 
                                    current time will be used.
        """
        self.userId = userId
        self.heartRate = float(heartRate)
        self.accelerometer = accelerometer
        self.timestamp = timestamp or datetime.utcnow().isoformat() + 'Z'

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the Data object to a dictionary.
        
        Returns:
            Dict[str, Any]: A dictionary representation of the Data object,
                          suitable for JSON serialization.
        """
        return {
            "userId": self.userId,
            "heartRate": self.heartRate,
            "accelerometer": self.accelerometer,
            "timestamp": self.timestamp
        }
