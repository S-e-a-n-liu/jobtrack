from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from app.deps import DB, CurrentUser, OwnedApplication
from app.models import WAITING_STATUSES, Application, Contact, Note, Status, StatusChange
from app.schemas import (
    ApplicationCreate,
    ApplicationMove,
    ApplicationOut,
    ApplicationSummary,
    ApplicationUpdate,
    ContactCreate,
    ContactOut,
    ContactUpdate,
    NoteCreate,
    NoteOut,
)
from app.services.applications import (
    apply_status_change,
    default_follow_up,
    next_position,
    reorder_column,
    today,
)

router = APIRouter(prefix="/applications", tags=["applications"])


# ---------------- Applications ----------------
@router.get("", response_model=list[ApplicationSummary])
def list_applications(
    user: CurrentUser,
    db: DB,
    status_filter: Status | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, max_length=100, description="Search company/role/location"),
) -> list[Application]:
    stmt = select(Application).where(Application.user_id == user.id)
    if status_filter:
        stmt = stmt.where(Application.status == status_filter.value)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Application.company.ilike(like),
                Application.role.ilike(like),
                Application.location.ilike(like),
            )
        )
    stmt = stmt.order_by(Application.status, Application.position, Application.id)
    return list(db.scalars(stmt).all())


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(body: ApplicationCreate, user: CurrentUser, db: DB) -> Application:
    data = body.model_dump()
    st = data.pop("status").value
    app = Application(**data, user_id=user.id, status=st)

    if st != Status.WISHLIST.value and app.applied_date is None:
        app.applied_date = today()
    if st in WAITING_STATUSES and app.follow_up_date is None:
        app.follow_up_date = default_follow_up(app.applied_date)

    app.position = next_position(db, user.id, st)
    db.add(app)
    db.add(StatusChange(application=app, from_status=None, to_status=st))
    db.commit()
    db.refresh(app)
    return app


@router.get("/{app_id}", response_model=ApplicationOut)
def get_application(app: OwnedApplication) -> Application:
    return app


@router.patch("/{app_id}", response_model=ApplicationOut)
def update_application(body: ApplicationUpdate, app: OwnedApplication, db: DB) -> Application:
    data = body.model_dump(exclude_unset=True)
    new_status = data.pop("status", None)

    # Cross-field check against existing values (the schema only sees what was sent).
    lo = data.get("salary_min", app.salary_min)
    hi = data.get("salary_max", app.salary_max)
    if lo is not None and hi is not None and lo > hi:
        raise HTTPException(status_code=422, detail="salary_min cannot be greater than salary_max")

    for field, value in data.items():
        if field in ("company", "role") and value is None:
            continue  # required fields can't be nulled
        setattr(app, field, value)

    if "follow_up_date" in data:
        app.reminder_sent = False

    if new_status is not None and new_status.value != app.status:
        old_status = app.status
        apply_status_change(db, app, new_status.value)
        if "follow_up_date" in data:  # an explicit date wins over the default
            app.follow_up_date = data["follow_up_date"]
        db.flush()
        reorder_column(db, app.user_id, old_status, None, 0)
        reorder_column(db, app.user_id, app.status, app, 10**9)  # put at the end

    db.commit()
    db.refresh(app)
    return app


@router.post("/{app_id}/move", response_model=ApplicationSummary)
def move_application(body: ApplicationMove, app: OwnedApplication, db: DB) -> Application:
    """Drag-and-drop: put the card in `status` column at index `position`."""
    old_status = app.status
    apply_status_change(db, app, body.status.value)
    db.flush()
    if old_status != app.status:
        reorder_column(db, app.user_id, old_status, None, 0)
    reorder_column(db, app.user_id, app.status, app, body.position)
    db.commit()
    db.refresh(app)
    return app


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(app: OwnedApplication, db: DB) -> None:
    user_id, st = app.user_id, app.status
    db.delete(app)
    db.flush()
    reorder_column(db, user_id, st, None, 0)
    db.commit()


# ---------------- Notes ----------------
@router.get("/{app_id}/notes", response_model=list[NoteOut])
def list_notes(app: OwnedApplication) -> list[Note]:
    return app.notes


@router.post("/{app_id}/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def add_note(body: NoteCreate, app: OwnedApplication, db: DB) -> Note:
    note = Note(application_id=app.id, content=body.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{app_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, app: OwnedApplication, db: DB) -> None:
    note = db.get(Note, note_id)
    if note is None or note.application_id != app.id:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()


# ---------------- Contacts ----------------
@router.post("/{app_id}/contacts", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
def add_contact(body: ContactCreate, app: OwnedApplication, db: DB) -> Contact:
    contact = Contact(application_id=app.id, **body.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def _owned_contact(db: DB, app: Application, contact_id: int) -> Contact:
    contact = db.get(Contact, contact_id)
    if contact is None or contact.application_id != app.id:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.patch("/{app_id}/contacts/{contact_id}", response_model=ContactOut)
def update_contact(contact_id: int, body: ContactUpdate, app: OwnedApplication, db: DB) -> Contact:
    contact = _owned_contact(db, app, contact_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/{app_id}/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, app: OwnedApplication, db: DB) -> None:
    db.delete(_owned_contact(db, app, contact_id))
    db.commit()
