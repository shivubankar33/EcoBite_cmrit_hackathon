"""Consumer recipe discovery and saved-recipe endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_consumer
from app.models.user import User
from app.schemas.recipes import (
    RecipeSuggestRequest,
    RecipeSuggestResponse,
    SaveRecipeRequest,
    SavedRecipeResponse,
)
from app.services import recipe_service

router = APIRouter(prefix="/recipes", tags=["Rescue Recipes"])


@router.post(
    "/suggest",
    response_model=RecipeSuggestResponse,
    summary="Suggest recipes from currently available surplus food",
)
def suggest_recipes_route(
    payload: RecipeSuggestRequest,
    _: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> RecipeSuggestResponse:
    """Generate AI suggestions when configured, otherwise use labeled curated recipes."""
    return recipe_service.suggest_recipes(db, payload)


@router.get(
    "/saved",
    response_model=list[SavedRecipeResponse],
    summary="List recipes saved by the authenticated consumer",
)
def list_saved_recipes_route(
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> list[SavedRecipeResponse]:
    return recipe_service.list_saved_recipes(db, current_user)


@router.post(
    "/saved",
    response_model=SavedRecipeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a suggested recipe for the authenticated consumer",
)
def save_recipe_route(
    payload: SaveRecipeRequest,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> SavedRecipeResponse:
    return recipe_service.save_recipe(db, current_user, payload)


@router.delete(
    "/saved/{recipe_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a saved recipe owned by the authenticated consumer",
)
def delete_saved_recipe_route(
    recipe_id: int,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> Response:
    recipe_service.delete_saved_recipe(db, current_user, recipe_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
