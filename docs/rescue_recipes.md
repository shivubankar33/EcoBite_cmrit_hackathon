# Rescue Recipe Discovery

EcoBite's consumer recipe page suggests recipes from currently available marketplace
listings. Consumers can choose listings and add optional preferences. Suggestions keep
the listing IDs that supplied their surplus ingredients and use actual listing images
when available.

## AI configuration and fallback

The backend optionally calls Google's Gemini text-generation API when `GEMINI_API_KEY`
is configured in `backend/.env`. `GEMINI_MODEL` selects the model and defaults to
`gemini-2.5-flash`. The key stays on the backend; it is never sent to the browser. Do
not reuse the Google Maps key for recipe generation.

Without a Gemini key, or when the AI service fails, the API reports that condition and
returns clearly labeled curated suggestions for supported available-food combinations.
If there is no matching curated recipe, the API returns an explicit unavailable message
instead of inventing a listing or recipe result.

Generated recipe cards do not include nutrition, freshness, shelf-life, or food-safety
claims. Recipe suggestions are ideas; users should check ingredients and apply their
own food-handling judgment.

## API

- `POST /api/recipes/suggest` — accepts optional `listing_ids`, `preferences`, and
  `max_recipes`; only active, unexpired, in-stock listings can be used.
- `GET /api/recipes/saved` — lists the authenticated consumer's saved recipes.
- `POST /api/recipes/saved` — saves a recipe snapshot; repeated saves are idempotent.
- `DELETE /api/recipes/saved/{recipe_id}` — removes a recipe owned by that consumer.

Apply the database migration with:

```powershell
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```
