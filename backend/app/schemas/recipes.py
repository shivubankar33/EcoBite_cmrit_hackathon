"""Request and response schemas for AI-assisted rescue recipes."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RecipeSuggestRequest(BaseModel):
    """Optional listing selection and preferences for live recipe suggestions."""

    model_config = ConfigDict(extra="forbid")

    listing_ids: list[int] | None = Field(default=None, min_length=1, max_length=20)
    preferences: str | None = Field(default=None, max_length=500)
    max_recipes: int = Field(default=3, ge=1, le=5)


class RecipeIngredient(BaseModel):
    """Ingredient with its source surplus listing or an explicit pantry-staple label."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=180)
    quantity: str = Field(min_length=1, max_length=160)
    listing_ids: list[int] = Field(default_factory=list, max_length=20)
    pantry_staple: bool = False
    available_quantity: str | None = Field(default=None, max_length=400)

    @model_validator(mode="after")
    def validate_source(self) -> RecipeIngredient:
        if self.pantry_staple and self.listing_ids:
            raise ValueError("Pantry staples cannot reference surplus listings.")
        if not self.pantry_staple and not self.listing_ids:
            raise ValueError("Each surplus ingredient must reference an available listing.")
        return self


class RecipeCard(BaseModel):
    """Validated recipe card returned by the suggestion and saved-recipe APIs."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=180)
    summary: str = Field(min_length=1, max_length=500)
    ingredients: list[RecipeIngredient] = Field(min_length=1, max_length=20)
    instructions: list[str] = Field(min_length=2, max_length=12)
    prep_time_minutes: int = Field(ge=1, le=300)
    listing_ids: list[int] = Field(min_length=1, max_length=20)
    image_url: str | None = Field(default=None, max_length=2000)
    source: Literal["ai", "curated"]


class RecipeSuggestResponse(BaseModel):
    """Recipe suggestions and an explicit indication of AI/fallback availability."""

    recipes: list[RecipeCard]
    source: Literal["ai", "curated", "unavailable"]
    message: str


class SaveRecipeRequest(BaseModel):
    """Recipe snapshot a consumer wants to save."""

    model_config = ConfigDict(extra="forbid")

    recipe: RecipeCard


class SavedRecipeResponse(BaseModel):
    """Saved recipe and database identifier."""

    id: int
    recipe: RecipeCard
    created_at: datetime
