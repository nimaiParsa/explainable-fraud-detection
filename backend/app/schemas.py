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

class TransactionCreate(BaseModel):
    user_id: int  # sender/account owner
    receiver_user_id: Optional[int] = None  # recipient
    amount: float
    merchant: str
    raw_payload: Optional[dict] = None

class TransactionResponse(BaseModel):
    id: int
    user_id: Optional[int]  # sender/account owner
    receiver_user_id: Optional[int]  # recipient
    amount: float
    merchant: Optional[str]
    timestamp: datetime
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
    
    class Config:
        from_attributes = True
