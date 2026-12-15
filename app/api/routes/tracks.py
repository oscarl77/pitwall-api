from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.track_outline import TrackOutline
from app.repositories.track_outlines import load_track_outline_for_session
from app.schemas.track_outline import TrackOutlineRead

router = APIRouter(prefix="/tracks", tags=["tracks"])


@router.get("/{session_key}", response_model=TrackOutlineRead)
def get_track_outline(
    session_key: int,
    response: Response,
    db: Session = Depends(get_db),
) -> TrackOutline:
    outline = load_track_outline_for_session(db, session_key)
    if outline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No track outline for this session.",
        )
    # An outline never changes once built, so let browsers and CDNs cache it.
    response.headers["Cache-Control"] = "public, max-age=86400"
    return outline