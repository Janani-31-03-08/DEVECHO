from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Document
from app.schemas.schemas import DocumentOut, DocumentUploadResponse
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    run_intelligence: bool = Query(default=True, description="Run intelligence modules after ingestion"),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required.")
    content = await file.read()
    service = IngestionService()
    return service.ingest_file(db=db, filename=file.filename, content=content, run_intelligence=run_intelligence)


@router.get("", response_model=List[DocumentOut])
def list_documents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.uploaded_at.desc()).offset(skip).limit(limit).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    from pathlib import Path
    from ai_engine.vector_store.chroma_manager import ChromaDBManager
    from app.config import get_settings

    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    filename = doc.filename
    file_path = doc.file_path

    settings = get_settings()
    chroma_manager = ChromaDBManager(persist_directory=settings.chroma_persist_dir)
    if chroma_manager.get_collection_count() > 0:
        chroma_manager.delete_document(str(document_id))

    db.delete(doc)
    db.commit()

    if file_path:
        try:
            Path(file_path).unlink(missing_ok=True)
        except OSError:
            pass

    return {"status": "deleted", "document_id": document_id, "filename": filename}
