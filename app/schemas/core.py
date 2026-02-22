from datetime import date, datetime, time
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, model_validator


# --- Plan Schema ---
class PlanBase(BaseModel):
    name_plan: str = Field(..., min_length=1, max_length=50)
    id_pool: int = 0
    price: float = Field(..., ge=0)
    vat: float = 0
    desc_plan: Optional[str] = None
    on_login: Optional[str] = None
    on_logout: Optional[str] = None
    validity: int
    validity_unit: str = Field(..., pattern="^(Mins|Hrs|Days|Months)$")
    limit_rate: Optional[str] = None
    limit_uptime: Optional[int] = 0
    limit_bytes: Optional[int] = 0
    type: str = Field(..., pattern="^(Hotspot|PPPoE)$")
    routers: str
    enabled: bool = True
    radius_group_name: Optional[str] = None


class PlanCreate(PlanBase):
    pass


class PlanResponse(PlanBase):
    id: int

    class Config:
        from_attributes = True


# --- Customer Schema ---
class CustomerBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=55)
    fullname: str
    email: Optional[EmailStr] = None
    phonenumber: str
    address: Optional[str] = None
    city: Optional[str] = None
    router_id: Optional[int] = None
    plan_id: Optional[int] = None
    type: str = Field("Hotspot", pattern="^(Hotspot|PPPoE)$")
    status: str = Field("Active", pattern="^(Active|Inactive)$")
    auto_renewal: bool = False


class CustomerCreate(CustomerBase):
    password: str = Field(..., min_length=4)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class CustomerResponse(CustomerBase):
    id: int
    created_at: datetime
    balance: float

    class Config:
        from_attributes = True


# --- Voucher Schema ---
class VoucherBase(BaseModel):
    type: str = Field("Hotspot", pattern="^(Hotspot|PPPoE)$")
    routers: str
    plan_id: int
    status: str = Field("unused", pattern="^(unused|used)$")


class VoucherCreate(VoucherBase):
    count: int = Field(1, ge=1, le=100)
    prefix: Optional[str] = None


class VoucherResponse(VoucherBase):
    id: int
    code: str
    generated_by: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- Router Schema ---
class RouterBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=32)
    ip_address: str
    username: str
    description: Optional[str] = None
    coordinates: Optional[str] = ""
    status: str = Field("Online", pattern="^(Online|Offline)$")
    coverage: str = "0"
    enabled: bool = True


class RouterCreate(RouterBase):
    password: str


class RouterUpdate(RouterBase):
    password: Optional[str] = None
    name: Optional[str] = None
    ip_address: Optional[str] = None
    username: Optional[str] = None


class RouterResponse(RouterBase):
    id: int
    last_seen: Optional[datetime] = None

    class Config:
        from_attributes = True
