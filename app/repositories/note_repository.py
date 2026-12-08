from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.note import Note


class NoteRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_owner(self, owner_id: str) -> list[Note]:
        return list(self.db.scalars(
            select(Note)
            .where(Note.owner_id == owner_id)
            .order_by(Note.created_at.desc(), Note.id.desc())
        ))

    def get_for_owner(self, note_id: int, owner_id: str) -> Note | None:
        return self.db.scalar(select(Note).where(Note.id == note_id, Note.owner_id == owner_id))

    def create(self, owner_id: str, title: str, content: str) -> Note:
        note = Note(owner_id=owner_id, title=title, content=content)
        self.db.add(note)
        self.db.commit()
        self.db.refresh(note)
        return note

    def update(self, note: Note, title: str, content: str) -> Note:
        note.title = title
        note.content = content
        self.db.commit()
        self.db.refresh(note)
        return note

    def delete(self, note: Note) -> None:
        self.db.delete(note)
        self.db.commit()
