"""Input validation schemas using Pydantic."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional


class RegisterInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: str = Field(default="renter", pattern="^(renter|owner)$")
    company: str = ""


class LoginInput(BaseModel):
    email: EmailStr
    password: str
    totp_code: str = ""


class EquipmentInput(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    type: str = Field(min_length=2, max_length=50)
    description: str = ""
    hourly_rate: float = Field(ge=0, default=0)
    daily_rate: float = Field(ge=0, default=0)
    monthly_rate: float = Field(ge=0, default=0)
    location: str = ""
    lat: float = Field(ge=-90, le=90, default=0.0)
    lon: float = Field(ge=-180, le=180, default=0.0)
    photos: list[str] = []


class ShowcaseEquipmentInput(BaseModel):
    """Extended equipment input for Showcase module."""
    title: str = Field(min_length=2, max_length=100)
    category: str = Field(default="other")
    engine_type: str = Field(default="diesel")
    description: str = Field(default="", max_length=5000)
    year: int = Field(ge=1950, le=2030, default=2020)
    hours: int = Field(ge=0, default=0)
    weight_kg: int = Field(ge=0, default=0)
    power_kw: int = Field(ge=0, default=0)
    depth_capacity: float = Field(ge=0, default=0)
    has_gps: bool = False
    has_telematics: bool = False
    certificates: list[str] = []
    price_hour: float = Field(ge=0, default=0)
    price_day: float = Field(ge=0, default=0)
    price_week: float = Field(ge=0, default=0)
    price_month: float = Field(ge=0, default=0)
    deposit: float = Field(ge=0, default=0)
    delivery: str = Field(default="negotiable", pattern="^(included|separate|negotiable)$")
    delivery_radius_km: int = Field(ge=0, le=1000, default=100)
    location: str = ""
    lat: float = Field(ge=-90, le=90, default=0.0)
    lon: float = Field(ge=-180, le=180, default=0.0)
    video_url: str = ""
    features: str = ""
    special_conditions: str = ""
    insurance_included: bool = False


class OrderInput(BaseModel):
    equipment_id: int
    start_date: str = Field(min_length=10)  # ISO date
    end_date: str = Field(min_length=10)
    total_price: float = Field(ge=0, default=0)
    deposit: float = Field(ge=0, default=0)


class RatingInput(BaseModel):
    acc: float = Field(ge=0, le=100)
    fin: float = Field(ge=0, le=100)
    perf: float = Field(ge=0, le=100)


class KYCInput(BaseModel):
    document_type: str = Field(pattern="^(passport|id_card|driver_license)$")
    document_number: str = Field(min_length=3, max_length=50)
    country: str = Field(min_length=2, max_length=3)
    company_name: str = ""
    company_reg_number: str = ""


class EscrowInput(BaseModel):
    order_id: int
    amount: float = Field(gt=0)
    owner_id: int
    currency: str = Field(default="EUR", pattern="^(EUR|GBP|CHF)$")
    deposit: Optional[float] = None


class SigningInput(BaseModel):
    order_id: int
    document_type: str = Field(pattern="^(rental_agreement|handover_act|return_act)$")
    signers: list[int] = Field(min_length=1)
