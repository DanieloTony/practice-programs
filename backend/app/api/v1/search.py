from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.dependencies.auth import get_current_user
from app.schemas.search import SearchRequest, SearchResponse
from app.services.retrieval import RetrievalService

router = APIRouter()

@router.post("/", response_model=SearchResponse)
def search(
    request: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        retrieval_service = RetrievalService(db)
        results = retrieval_service.similarity_search(
            query=request.query,
            user_id=current_user.id,
            top_k=request.top_k
        )
        return SearchResponse(results=results)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
