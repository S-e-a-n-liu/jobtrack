from fastapi import APIRouter, HTTPException, status

from app.deps import DB, CurrentUser
from app.models import User
from app.schemas import PasswordChange, ResumeIn, ResumeOut, UserOut, UserUpdate
from app.security import hash_password, verify_password

router = APIRouter(prefix="/users", tags=["users"])


def to_user_out(user: User) -> UserOut:
    out = UserOut.model_validate(user)
    out.has_resume = bool((user.resume_text or "").strip())
    return out


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser) -> UserOut:
    return to_user_out(user)


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: CurrentUser, db: DB) -> UserOut:
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, field, value)
    db.commit()
    return to_user_out(user)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordChange, user: CurrentUser, db: DB) -> None:
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.hashed_password = hash_password(body.new_password)
    db.commit()


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(user: CurrentUser, db: DB) -> None:
    db.delete(user)
    db.commit()


@router.get("/me/resume", response_model=ResumeOut)
def get_resume(user: CurrentUser) -> ResumeOut:
    return ResumeOut(resume_text=user.resume_text or "")


@router.put("/me/resume", response_model=ResumeOut)
def save_resume(body: ResumeIn, user: CurrentUser, db: DB) -> ResumeOut:
    user.resume_text = body.resume_text
    db.commit()
    return ResumeOut(resume_text=user.resume_text)
