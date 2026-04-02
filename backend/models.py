from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime
from sqlalchemy.sql import func
from database import Base

class Donor(Base):
    __tablename__ = "donors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False, unique=True)
    email = Column(String, nullable=False)
    password = Column(String, nullable=False)
    blood_type = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    is_available = Column(Boolean, default=True)
    has_recent_illness = Column(Boolean, default=False)
    last_donated = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())


class BloodRequest(Base):
    __tablename__ = "blood_requests"

    id = Column(Integer, primary_key=True, index=True)
    hospital_name = Column(String, nullable=False)
    hospital_phone = Column(String, nullable=False)
    blood_type = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(String, default="pending")  # pending, matched, fulfilled
    matched_donor_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())


class DonorResponse(Base):
    __tablename__ = "donor_responses"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, nullable=False)
    donor_id = Column(Integer, nullable=False)
    response = Column(String, nullable=True)  # accepted, declined, no_response
    contacted_at = Column(DateTime, default=func.now())