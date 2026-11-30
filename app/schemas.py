from datetime import datetime, date
from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Literal["user", "admin"] = "user"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str


class LoginOut(BaseModel):
    message: str
    token_type: str
    access_token: str
    user: UserOut


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    reset_code: Optional[str] = None
    email: Optional[EmailStr] = None
    new_password: str = Field(..., min_length=6)


class StationCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=10)
    name: str
    city: str


class StationOut(StationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class TrainCreate(BaseModel):
    train_number: str
    name: str
    source: str
    destination: str
    departure_time: str = "06:10"
    arrival_time: str = "11:20"
    fare: float = Field(..., gt=0)
    total_seats: int = Field(..., gt=0)


class TrainUpdate(BaseModel):
    name: Optional[str] = None
    source: Optional[str] = None
    destination: Optional[str] = None
    departure_time: Optional[str] = None
    arrival_time: Optional[str] = None
    fare: Optional[float] = Field(None, gt=0)
    total_seats: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None


class TrainOut(TrainCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    available_seats: int
    is_active: bool


class BookingCreate(BaseModel):
    train_id: int
    journey_date: date
    seats: int = Field(1, gt=0, le=6)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pnr: str
    user_id: int
    train_id: int
    journey_date: date
    seats_booked: int
    total_fare: float
    payment_status: str
    status: str
    booked_at: datetime
    train: Optional[TrainOut] = None
