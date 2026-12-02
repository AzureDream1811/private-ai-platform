from pydantic import BaseModel, ConfigDict


class RegisterResponse(BaseModel):

    message: str


class LoginResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
