from typing import Optional
from sqlmodel import SQLModel, Field, JSON, Column
from datetime import datetime

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    display_name: Optional[str] = None
    role: str = Field(default="user")  # user, admin, analyst
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    # Customer details
    age: Optional[int] = None  # CustomerAge
    occupation: Optional[str] = None  # CustomerOccupation
    login_attempts: int = Field(default=0)  # LoginAttempts
    account_balance: float = Field(default=0.0)  # AccountBalance

class Transaction(SQLModel, table=True):
    # TransactionID
    id: Optional[int] = Field(default=None, primary_key=True)
    # AccountID -> foreign key to `user.id`
    account_id: Optional[int] = Field(default=None, foreign_key="user.id")
    # TransactionAmount
    transaction_amount: float = Field(default=0.0)
    # TransactionDate
    transaction_date: datetime = Field(default_factory=datetime.utcnow)
    # TransactionType (e.g., debit/credit)
    transaction_type: Optional[str] = None
    # Location (city/country or geo string)
    location: Optional[str] = None
    # DeviceID
    device_id: Optional[str] = None
    # IP Address
    ip_address: Optional[str] = None
    # MerchantID
    merchant_id: Optional[int] = None
    # Channel (ATM/ONLINE/BRANCH)
    channel: Optional[str] = Field(default="ONLINE")
    # TransactionDuration (seconds)
    transaction_duration: Optional[float] = None
    # Transaction status based on fraud detection decision
    status: Optional[str] = Field(default="PENDING")  # PENDING, APPROVED, BLOCKED, CHALLENGED, ESCALATED
    # Keep raw payload for original data
    raw_payload: Optional[dict] = Field(default=None, sa_column=Column(JSON))

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    txn_id: Optional[int] = None
    actor: Optional[str] = None
    action: Optional[str] = None
    model_name: Optional[str] = None
    # Fraud detection model outputs
    model_score: Optional[float] = None  # Fraud probability score
    shap_values: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # SHAP feature importance
    top_features: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # Top contributing features
    # LLM interaction
    prompt: Optional[str] = None  # Prompt sent to LLM
    llm_response: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # Raw LLM response
    explanation: Optional[str] = None  # Human-readable explanation from LLM
    raw_response: Optional[dict] = Field(default=None, sa_column=Column(JSON))  # Complete decision dict
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ConsentProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    profile: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Memory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    key: Optional[str] = None
    value: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
