from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime

class ChatRequest(BaseModel):
    user_id: int
    txn_id: Optional[int]
    message: str

class ChatResponse(BaseModel):
    reply: str
    decision: Optional[dict] = None

class ConsentUpdate(BaseModel):
    user_id: int
    profile: dict

class AuditEntry(BaseModel):
    txn_id: Optional[int]
    actor: str
    action: str
    model_name: Optional[str]
    prompt: Optional[str]
    raw_response: Optional[dict]


class OverwriteRequest(BaseModel):
    action: str  # PASS, BLOCK, CHALLENGE, ESCALATE_ANALYST
    note: Optional[str] = None


class OverwriteResponse(BaseModel):
    txn_id: int
    previous_status: Optional[str]
    new_status: Optional[str]
    action: str
    audit_id: Optional[int]

class TransactionCreate(BaseModel):
    account_id: int  # AccountID -> foreign key to user.id
    transaction_amount: float  # TransactionAmount
    transaction_type: Optional[str] = None  # TransactionType (debit/credit)
    location: Optional[str] = None  # Location
    device_id: Optional[str] = None  # DeviceID
    ip_address: Optional[str] = None  # IP Address
    merchant_id: Optional[int] = None  # MerchantID
    channel: Optional[str] = "ONLINE"  # Channel (ATM/ONLINE/BRANCH)
    transaction_duration: Optional[float] = None  # TransactionDuration (seconds)
    raw_payload: Optional[dict] = None

class TransactionResponse(BaseModel):
    id: int
    account_id: Optional[int]
    transaction_amount: float
    transaction_date: datetime
    transaction_type: Optional[str]
    location: Optional[str]
    device_id: Optional[str]
    ip_address: Optional[str]
    merchant_id: Optional[int]
    channel: Optional[str]
    transaction_duration: Optional[float]
    status: Optional[str]
    raw_payload: Optional[dict]
    
    class Config:
        from_attributes = True

# Auth schemas
class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str
    display_name: Optional[str] = None
    role: Optional[str] = "user"

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    display_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    age: Optional[int] = None
    occupation: Optional[str] = None
    login_attempts: int = 0
    account_balance: float = 0.0
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    age: Optional[int] = None
    occupation: Optional[str] = None
    account_balance: Optional[float] = None
    login_attempts: Optional[int] = None
