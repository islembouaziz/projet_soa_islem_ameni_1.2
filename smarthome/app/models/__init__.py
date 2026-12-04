"""
SmartHome — SQLAlchemy ORM Models
"""

from app.models.user import User
from app.models.property import Property
from app.models.property_image import PropertyImage
from app.models.prediction import Prediction
from app.models.favorite import Favorite
from app.models.enquiry import Enquiry

__all__ = [
    "User",
    "Property",
    "PropertyImage",
    "Prediction",
    "Favorite",
    "Enquiry",
]
