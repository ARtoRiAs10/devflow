from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user_id, hash_password
from .database import get_db
from .models import User
from .ratelimit import limiter
from .schemas import UserCreate, UserList, UserResponse, UserUpdate

router = APIRouter()


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user (public; optional password enables login)",
)
@limiter.limit("10/minute")
def create_user(request: Request, payload: UserCreate, db: Session = Depends(get_db)):
    data = payload.model_dump(exclude={"password"})
    user = User(
        **data,
        password_hash=hash_password(payload.password) if payload.password else None,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(  # noqa: B904 - intentional 409 translation
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already exists",
        )


@router.get(
    "/",
    response_model=UserList,
    summary="List active users (paginated)",
    dependencies=[Depends(get_current_user_id)],
)
def list_users(
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.is_active.is_(True))  # noqa: E712
    total = q.count()
    users = q.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
    return UserList(users=users, total=total, skip=skip, limit=limit)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID",
    dependencies=[Depends(get_current_user_id)],
)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user details",
    dependencies=[Depends(get_current_user_id)],
)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete a user",
    dependencies=[Depends(get_current_user_id)],
)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_active = False  # soft delete — data preserved, not returned in lists
    db.commit()
