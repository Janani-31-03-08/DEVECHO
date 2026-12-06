import hashlib
from pathlib import Path
from fastapi import HTTPException, status
from app.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_file_extension(filename: str) -> str:
    """Validate that the uploaded file has an allowed extension."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return ext


def validate_file_size(content: bytes) -> None:
    """Validate that the uploaded file is non-empty and within size limits."""
    settings = get_settings()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )


def compute_file_hash(content: bytes) -> str:
    """Compute SHA-256 hash of file bytes for duplicate detection."""
    return hashlib.sha256(content).hexdigest()
