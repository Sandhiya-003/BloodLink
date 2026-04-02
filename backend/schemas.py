from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# Donor Schemas
class DonorCreate(BaseModel):
    name: str
    phone: str
    email: str
    password: str
    blood_type: str
    latitude: float
    longitude: float
    is_available: bool = True
    has_recent_illness: bool = False
    last_donated: Optional[str] = None


class DonorUpdate(BaseModel):
    is_available: Optional[bool] = None
    has_recent_illness: Optional[bool] = None
    last_donated: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class DonorOut(BaseModel):
    id: int
    name: str
    phone: str
    blood_type: str
    latitude: float
    longitude: float
    is_available: bool
    has_recent_illness: bool
    last_donated: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# Blood Request Schemas
class BloodRequestCreate(BaseModel):
    hospital_name: str
    hospital_phone: str
    blood_type: str
    latitude: float
    longitude: float


class BloodRequestOut(BaseModel):
    id: int
    hospital_name: str
    hospital_phone: str
    blood_type: str
    latitude: float
    longitude: float
    status: str
    matched_donor_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# Donor Response Schema
class DonorResponseCreate(BaseModel):
    request_id: int
    donor_id: int
    response: str  # accepted, declined, no_response


class DonorResponseOut(BaseModel):
    id: int
    request_id: int
    donor_id: int
    response: Optional[str]
    contacted_at: datetime

    class Config:
        from_attributes = True

class DonorLogin(BaseModel):
    phone: str
    email: str
    password: str