from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import List, Optional
from app.routes.auth import get_current_user
from app.services.db import db
from app.models.schemas import HistoryListResponse

router = APIRouter(prefix="/history", tags=["History"])

@router.get("", response_model=List[HistoryListResponse])
async def get_history(
    q: Optional[str] = Query(None, description="Recherche par URL ou Titre"),
    tech: Optional[str] = Query(None, description="Filtrer par technologie (ex: Shopify, WordPress)"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """Récupère l'historique des scrapings de l'utilisateur connecté avec recherche et filtres."""
    where_clause = {"userId": current_user["id"]}
    
    # Text search
    if q:
        where_clause["OR"] = [
            {"url": {"contains": q, "mode": "insensitive"}},
            {"title": {"contains": q, "mode": "insensitive"}},
            {"description": {"contains": q, "mode": "insensitive"}},
        ]
        
    # Filter by tech stack (stored as Json array in database)
    history = await db.scrapedpage.find_many(
        where=where_clause,
        order={"createdAt": "desc"},
        take=100
    )
    
    # Filter by technology in Python to be database provider agnostic
    if tech:
        filtered = []
        for item in history:
            techs = item.techStack or []
            if any(tech.lower() in t.lower() for t in techs):
                filtered.append(item)
        history = filtered
        
    # Apply pagination
    paginated = history[offset:offset + limit]
    
    return [
        HistoryListResponse(
            id=item.id,
            url=item.url,
            title=item.title or "Sans titre",
            createdAt=item.createdAt,
            status="SUCCESS",
            techStack=item.techStack
        )
        for item in paginated
    ]

@router.delete("/{scrape_id}")
async def delete_scrape_item(scrape_id: str, current_user: dict = Depends(get_current_user)):
    """Supprime un scraping spécifique de l'historique de l'utilisateur."""
    item = await db.scrapedpage.find_first(
        where={
            "id": scrape_id,
            "userId": current_user["id"]
        }
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Enregistrement introuvable ou non autorisé."
        )
        
    await db.scrapedpage.delete(where={"id": scrape_id})
    return {"message": "Enregistrement supprimé avec succès."}

@router.delete("")
async def clear_all_history(current_user: dict = Depends(get_current_user)):
    """Vide tout l'historique de l'utilisateur connecté."""
    result = await db.scrapedpage.delete_many(
        where={"userId": current_user["id"]}
    )
    return {"message": f"Historique vidé avec succès ({result} éléments supprimés)."}
