"""Public carbon-factor catalogue routes."""

from fastapi import APIRouter

from app.schemas.carbon import CarbonFactorCatalogResponse
from app.services.carbon_service import build_factor_catalog

router = APIRouter(prefix="/carbon", tags=["Carbon Impact"])


@router.get(
    "/factors",
    response_model=CarbonFactorCatalogResponse,
    summary="List versioned documented food emission factors",
)
def get_carbon_factors() -> CarbonFactorCatalogResponse:
    """Return the public factor catalogue and its estimation assumptions."""
    return build_factor_catalog()
