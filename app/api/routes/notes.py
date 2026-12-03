from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import get_current_user_id, get_note_repository
from app.models.note import Note
from app.repositories.note_repository import NoteRepository
from app.schemas.note import NoteCreate, NoteRead, NoteUpdate

router = APIRouter(prefix="/notes", tags=["notes"])


def _get_owned_note_or_404(repo: NoteRepository, note_id: int, user_id: str) -> Note:
    note = repo.get_for_owner(note_id, user_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return note


@router.get("", response_model=list[NoteRead])
def list_notes(
    user_id: str = Depends(get_current_user_id),
    repo: NoteRepository = Depends(get_note_repository),
):
    return repo.list_for_owner(user_id)


@router.get("/{note_id}", response_model=NoteRead)
def get_note(
    note_id: int,
    user_id: str = Depends(get_current_user_id),
    repo: NoteRepository = Depends(get_note_repository),
):
    return _get_owned_note_or_404(repo, note_id, user_id)


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreate,
    user_id: str = Depends(get_current_user_id),
    repo: NoteRepository = Depends(get_note_repository),
):
    return repo.create(owner_id=user_id, title=payload.title, content=payload.content)


@router.put("/{note_id}", response_model=NoteRead)
def update_note(
    note_id: int,
    payload: NoteUpdate,
    user_id: str = Depends(get_current_user_id),
    repo: NoteRepository = Depends(get_note_repository),
):
    note = _get_owned_note_or_404(repo, note_id, user_id)
    return repo.update(note, title=payload.title, content=payload.content)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    user_id: str = Depends(get_current_user_id),
    repo: NoteRepository = Depends(get_note_repository),
):
    note = _get_owned_note_or_404(repo, note_id, user_id)
    repo.delete(note)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
