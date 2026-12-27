from pydantic import BaseModel, Field, ConfigDict


class OrderCreate(BaseModel):
    customer_id: str = Field(min_length=1, max_length=64)
    restaurant_id: str = Field(min_length=1, max_length=64)
    total: float = Field(gt=0)
    restaurant_lat: float = Field(ge=-90, le=90)
    restaurant_lng: float = Field(ge=-180, le=180)

class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    total: float


class StatusUpdate(BaseModel):
    status: str

    
class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
