from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import FileMetadata, User

router = APIRouter(prefix="/files", tags=["Files"])


@router.get("/{file_id}")
def download_private_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Protected private evidence download enforcing owner or Faculty/Admin RBAC."""
    meta = db.query(FileMetadata).filter(FileMetadata.id == file_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="File not found")

    if current_user.primary_role == "STUDENT" and meta.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to private evidence file")

    return FileResponse(
        path=meta.storage_path,
        filename=meta.original_filename,
        media_type=meta.content_type,
    )
