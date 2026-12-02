from fastapi import APIRouter, HTTPException, status, Response, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user_id
from app.database import get_db
from app.schema import NoteRead, NoteCreate, NoteUpdate
from app.models import Note

router = APIRouter(prefix="/notes", tags=["notes"])

def get_owned_note(note_id: int, user_id: str, db: Session) -> Note:
    note = db.scalar(select(Note).where(Note.id == note_id, Note.owner_id == user_id))
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return note

@router.get("", response_model=list[NoteRead])
def list_notes(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)) -> list[Note]:
    return list(db.scalars(
        select(Note).where(Note.owner_id == user_id).order_by(Note.created_at.desc())
    ))

@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)) -> Note:
    return get_owned_note(note_id=note_id, user_id=user_id, db=db)

@router.put("/{note_id}", response_model=NoteRead)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    note = get_owned_note(note_id, user_id, db)
    note.title = payload.title
    note.content = payload.content
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    note = get_owned_note(note_id=note_id, user_id=user_id, db=db)
    db.delete(note)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(
        payload: NoteCreate,
        user_id: str = Depends(get_current_user_id),
        db: Session = Depends(get_db)
):
    note = Note(owner_id=user_id, **payload.model_dump())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note