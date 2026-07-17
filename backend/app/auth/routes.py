from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.schemas import TokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.auth.service import AuthService
from app.auth.security import decode_access_token
from app.database import get_collection

router = APIRouter()
security = HTTPBearer(auto_error=False)


async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authentication token")
    try:
        payload = decode_access_token(credentials.credentials)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = get_collection("users").find_one({"email": email})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@router.post("/register", response_model=TokenResponse)
async def register_user(payload: UserRegisterRequest) -> TokenResponse:
    service = AuthService()
    try:
        user = await service.register_user(email=payload.email, password=payload.password, full_name=payload.full_name, role=payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    token = await service.create_token(user)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login_user(payload: UserLoginRequest) -> TokenResponse:
    service = AuthService()
    user = await service.authenticate_user(email=payload.email, password=payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = await service.create_token(user)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_current_profile(user: dict = Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=str(user.get("_id") or user.get("id") or user.get("email")), email=user["email"], full_name=user.get("full_name"), role=user.get("role", "warehouse_operator"))
