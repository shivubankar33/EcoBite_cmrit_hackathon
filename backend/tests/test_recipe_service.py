from __future__ import annotations

import json
from decimal import Decimal
from io import BytesIO

import pytest

from app.services import recipe_service


def test_gemini_recipe_uses_database_listing_names_and_stock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(recipe_service.settings, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(recipe_service.settings, "GEMINI_MODEL", "test-model")
    response_data = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "recipes": [
                                        {
                                            "title": "Fruit Bowl",
                                            "summary": "A quick fruit idea.",
                                            "ingredients": [
                                                {
                                                    "name": "Invented ingredient name",
                                                    "quantity": "1 cup",
                                                    "listing_ids": [11],
                                                    "pantry_staple": False,
                                                },
                                                {
                                                    "name": "Salt",
                                                    "quantity": "to taste",
                                                    "listing_ids": [],
                                                    "pantry_staple": True,
                                                },
                                            ],
                                            "instructions": ["Cut the fruit.", "Combine and serve."],
                                            "prep_time_minutes": 10,
                                        }
                                    ]
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        assert "test-model" in request.full_url
        return BytesIO(json.dumps(response_data).encode("utf-8"))

    monkeypatch.setattr(recipe_service, "urlopen", fake_urlopen)
    foods = [
        {
            "id": 11,
            "food_name": "Apples",
            "category": "fruits",
            "available_quantity": Decimal("4.00"),
            "quantity_unit": "pack",
            "image_url": "/uploads/apples.jpg",
        }
    ]

    recipes = recipe_service._generate_with_gemini(foods, "quick snack", 1)

    assert recipes[0].source == "ai"
    assert recipes[0].ingredients[0].name == "Apples"
    assert recipes[0].ingredients[0].available_quantity == "Apples: 4 pack currently listed"
    assert recipes[0].image_url == "/uploads/apples.jpg"
    assert captured["timeout"] == 20
    assert captured["request"].get_header("X-goog-api-key") == "test-key"


def test_gemini_recipe_rejects_unknown_listing_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(recipe_service.settings, "GEMINI_API_KEY", "test-key")
    response_data = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "recipes": [
                                        {
                                            "title": "Invalid",
                                            "summary": "Invalid listing reference.",
                                            "ingredients": [
                                                {
                                                    "name": "Not available",
                                                    "quantity": "1",
                                                    "listing_ids": [99],
                                                    "pantry_staple": False,
                                                }
                                            ],
                                            "instructions": ["Step one.", "Step two."],
                                            "prep_time_minutes": 5,
                                        }
                                    ]
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }
    def fake_urlopen(request, timeout):
        assert request.full_url.endswith(":generateContent")
        assert timeout == 20
        return BytesIO(json.dumps(response_data).encode("utf-8"))

    monkeypatch.setattr(recipe_service, "urlopen", fake_urlopen)

    with pytest.raises(ValueError, match="available listings"):
        recipe_service._generate_with_gemini(
            [
                {
                    "id": 11,
                    "food_name": "Apples",
                    "category": "fruits",
                    "available_quantity": Decimal("4.00"),
                    "quantity_unit": "pack",
                    "image_url": None,
                }
            ],
            None,
            1,
        )


def test_gemini_recipe_rejects_unsupported_safety_claims(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(recipe_service.settings, "GEMINI_API_KEY", "test-key")
    response_data = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "recipes": [
                                        {
                                            "title": "Guaranteed Safe Snack",
                                            "summary": "A tasty idea.",
                                            "ingredients": [
                                                {
                                                    "name": "Apples",
                                                    "quantity": "1 pack",
                                                    "listing_ids": [11],
                                                    "pantry_staple": False,
                                                }
                                            ],
                                            "instructions": ["Cut the apples.", "Serve."],
                                            "prep_time_minutes": 5,
                                        }
                                    ]
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }

    def fake_urlopen(request, timeout):
        assert request.full_url.endswith(":generateContent")
        assert timeout == 20
        return BytesIO(json.dumps(response_data).encode("utf-8"))

    monkeypatch.setattr(recipe_service, "urlopen", fake_urlopen)

    with pytest.raises(ValueError, match="unsupported nutrition or safety claim"):
        recipe_service._generate_with_gemini(
            [
                {
                    "id": 11,
                    "food_name": "Apples",
                    "category": "fruits",
                    "available_quantity": Decimal("4.00"),
                    "quantity_unit": "pack",
                    "image_url": None,
                }
            ],
            None,
            1,
        )
