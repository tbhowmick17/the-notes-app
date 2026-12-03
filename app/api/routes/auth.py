from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user_id, get_user_repository
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.user_repository import EmailAlreadyRegisteredError, UserRepository
from app.schemas.auth import LoginRequest, Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, repo: UserRepository = Depends(get_user_repository)):
    try:
        return repo.create(email=str(payload.email), password_hash=hash_password(payload.password))
    except EmailAlreadyRegisteredError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, repo: UserRepository = Depends(get_user_repository)):
    user = repo.get_by_email(str(payload.email))
    if not verify_password(payload.password, user.password_hash if user else None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # TODO: rate limiting / lockout against brute force
    token, expires_in = create_access_token(user.id, user.email)
    return Token(access_token=token, expires_in=expires_in)


@router.get("/me")
def read_me(user_id: str = Depends(get_current_user_id)):
    """Return the identity from the verified token (works for static and issued tokens)."""
    return {"user_id": user_id}
