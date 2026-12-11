import { useEffect, useState } from 'react';
import { ChefHat, Clock3, Heart, LoaderCircle, Sparkles, Trash2, Utensils } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import {
  deleteSavedRecipe,
  fetchConsumerListings,
  fetchSavedRecipes,
  saveRescueRecipe,
  suggestRescueRecipes,
} from '../../services/consumerService';

function recipeIdentity(recipe) {
  return `${recipe.title}:${recipe.listing_ids.join(',')}`;
}

function ListingImage({ recipe }) {
  if (recipe.image_url) {
    return (
      <img
        src={recipe.image_url}
        alt={recipe.title}
        className="h-full w-full object-cover"
      />
    );
  }

  return (
    <div
      className="flex h-full w-full items-center justify-center bg-light-secondary-container text-light-on-secondary-container"
      aria-label="No image was provided with the source food listing"
    >
      <Utensils className="h-10 w-10" aria-hidden="true" />
    </div>
  );
}

function RecipeCardView({ recipe, saved, onSave, onDelete, busy }) {
  return (
    <article className="overflow-hidden rounded-2xl border border-light-outline-variant/50 bg-light-surface-container-lowest shadow-[0_8px_24px_-8px_rgba(1,45,29,0.12)]">
      <div className="h-48 overflow-hidden">
        <ListingImage recipe={recipe} />
      </div>
      <div className="flex flex-col gap-gutter-md p-gutter-lg">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="font-body text-label-md text-light-secondary">
              {recipe.source === 'ai' ? 'AI suggestion' : 'Curated idea'}
            </p>
            <h2 className="mt-1 font-headline text-headline-sm text-light-on-surface">
              {recipe.title}
            </h2>
            <p className="mt-1 font-body text-body-sm text-light-on-surface-variant">
              {recipe.summary}
            </p>
          </div>
          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-light-surface-container-low px-2.5 py-1 font-body text-label-sm text-light-on-surface-variant">
            <Clock3 className="h-3.5 w-3.5" aria-hidden="true" />
            ~{recipe.prep_time_minutes} min prep
          </span>
        </div>

        <section>
          <h3 className="font-headline text-title-md text-light-on-surface">Ingredients</h3>
          <ul className="mt-2 flex flex-col gap-2">
            {recipe.ingredients.map((ingredient, index) => (
              <li
                key={`${ingredient.name}-${index}`}
                className="flex items-start justify-between gap-3 font-body text-body-sm text-light-on-surface-variant"
              >
                <span>
                  {ingredient.name}
                  {ingredient.pantry_staple && (
                    <span className="ml-2 rounded-full bg-light-surface-container-low px-2 py-0.5 text-label-sm">
                      pantry staple
                    </span>
                  )}
                </span>
                <span className="shrink-0 text-right">
                  {ingredient.quantity}
                  {ingredient.available_quantity &&
                    ingredient.available_quantity !== ingredient.quantity && (
                      <span className="block text-label-sm">
                        Stock: {ingredient.available_quantity}
                      </span>
                    )}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h3 className="font-headline text-title-md text-light-on-surface">Preparation</h3>
          <ol className="mt-2 flex flex-col gap-2">
            {recipe.instructions.map((step, index) => (
              <li
                key={`${index}-${step}`}
                className="flex gap-2 font-body text-body-sm text-light-on-surface-variant"
              >
                <span className="font-mono text-light-primary">{index + 1}.</span>
                <span>{step}</span>
              </li>
            ))}
          </ol>
        </section>

        {saved ? (
          <button
            type="button"
            onClick={onDelete}
            disabled={busy}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-light-outline-variant px-4 py-2 font-body text-label-lg text-light-on-surface-variant transition-colors hover:border-light-error hover:text-light-error disabled:opacity-60"
          >
            {busy ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
            Remove saved recipe
          </button>
        ) : (
          <button
            type="button"
            onClick={onSave}
            disabled={busy}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-light-primary px-4 py-2 font-body text-label-lg text-light-on-primary transition-colors hover:bg-light-primary/90 disabled:opacity-60"
          >
            {busy ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Heart className="h-4 w-4" />}
            Save recipe
          </button>
        )}
      </div>
    </article>
  );
}

export default function ConsumerRecipesPage() {
  const [listings, setListings] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [savedRecipes, setSavedRecipes] = useState([]);
  const [recipes, setRecipes] = useState([]);
  const [preferences, setPreferences] = useState('');
  const [sourceMessage, setSourceMessage] = useState('');
  const [view, setView] = useState('discover');
  const [loading, setLoading] = useState(true);
  const [suggesting, setSuggesting] = useState(false);
  const [busyRecipe, setBusyRecipe] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    let active = true;
    Promise.all([fetchConsumerListings(), fetchSavedRecipes()])
      .then(([listingData, savedData]) => {
        if (!active) return;
        const available = listingData.listings || [];
        setListings(available);
        setSelectedIds(available.slice(0, 20).map((listing) => listing.id));
        setSavedRecipes(savedData);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load food listings and saved recipes.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  function toggleListing(listingId) {
    if (selectedIds.includes(listingId)) {
      setSelectedIds((current) => current.filter((id) => id !== listingId));
    } else if (selectedIds.length >= 20) {
      setError('Choose up to 20 food listings for one recipe search.');
      return;
    } else {
      setSelectedIds((current) => [...current, listingId]);
    }
    setError('');
  }

  async function handleSuggest(event) {
    event.preventDefault();
    setError('');
    setNotice('');
    setSuggesting(true);
    try {
      const result = await suggestRescueRecipes({
        listing_ids: selectedIds,
        preferences: preferences.trim() || null,
        max_recipes: 3,
      });
      setRecipes(result.recipes || []);
      setSourceMessage(result.message || '');
      if (result.recipes?.length) setView('discover');
    } catch (err) {
      setError(err.message || 'Unable to generate recipe suggestions.');
    } finally {
      setSuggesting(false);
    }
  }

  async function handleSave(recipe) {
    const identity = recipeIdentity(recipe);
    setBusyRecipe(identity);
    setError('');
    setNotice('');
    try {
      const saved = await saveRescueRecipe(recipe);
      setSavedRecipes((current) => [
        saved,
        ...current.filter((item) => item.id !== saved.id),
      ]);
      setNotice(`Saved “${recipe.title}”.`);
    } catch (err) {
      setError(err.message || 'Unable to save this recipe.');
    } finally {
      setBusyRecipe('');
    }
  }

  async function handleDelete(saved) {
    const identity = recipeIdentity(saved.recipe);
    setBusyRecipe(identity);
    setError('');
    setNotice('');
    try {
      await deleteSavedRecipe(saved.id);
      setSavedRecipes((current) => current.filter((item) => item.id !== saved.id));
      setNotice(`Removed “${saved.recipe.title}” from saved recipes.`);
    } catch (err) {
      setError(err.message || 'Unable to remove this saved recipe.');
    } finally {
      setBusyRecipe('');
    }
  }

  const displayedRecipes =
    view === 'saved' ? savedRecipes.map((item) => ({ ...item, recipe: item.recipe })) : recipes;

  return (
    <ConsumerLayout
      title="Rescue Recipe Discovery"
      subtitle="Turn currently available surplus food into practical recipe ideas."
      actions={
        <div className="inline-flex rounded-full border border-light-outline-variant bg-light-surface-container-low p-1">
          <button
            type="button"
            onClick={() => setView('discover')}
            className={`rounded-full px-4 py-2 font-body text-label-md ${
              view === 'discover'
                ? 'bg-light-primary text-light-on-primary'
                : 'text-light-on-surface-variant'
            }`}
          >
            Discover
          </button>
          <button
            type="button"
            onClick={() => setView('saved')}
            className={`rounded-full px-4 py-2 font-body text-label-md ${
              view === 'saved'
                ? 'bg-light-primary text-light-on-primary'
                : 'text-light-on-surface-variant'
            }`}
          >
            Saved ({savedRecipes.length})
          </button>
        </div>
      }
    >
      {error && (
        <div
          role="alert"
          className="rounded-lg border border-light-error/30 bg-light-error-container px-gutter-md py-3 font-body text-body-sm text-light-on-error-container"
        >
          {error}
        </div>
      )}
      {notice && (
        <p
          role="status"
          className="rounded-lg bg-light-secondary-container px-gutter-md py-3 font-body text-body-sm text-light-on-secondary-container"
        >
          {notice}
        </p>
      )}

      {loading ? (
        <p className="font-body text-body-md text-light-on-surface-variant">
          Loading available surplus food…
        </p>
      ) : (
        <>
          {view === 'discover' && (
            <form
              onSubmit={handleSuggest}
              className="flex flex-col gap-gutter-lg rounded-2xl border border-light-outline-variant/50 bg-light-surface-container-lowest p-gutter-lg shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]"
            >
              <div>
                <h2 className="font-headline text-headline-sm text-light-on-surface">
                  Choose available food
                </h2>
                <p className="mt-1 font-body text-body-sm text-light-on-surface-variant">
                  Suggestions use live marketplace listings and their current stock. Select up to
                  20 items.
                </p>
              </div>

              {listings.length === 0 ? (
                <p className="font-body text-body-md text-light-on-surface-variant">
                  No available surplus listings right now. Check Explore Food later for new items.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {listings.map((listing) => (
                    <label
                      key={listing.id}
                      className="flex cursor-pointer items-start gap-3 rounded-xl border border-light-outline-variant/50 p-3 hover:border-light-secondary"
                    >
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(listing.id)}
                        onChange={() => toggleListing(listing.id)}
                        className="mt-1 h-4 w-4 accent-light-primary"
                      />
                      {listing.image_url ? (
                        <img
                          src={listing.image_url}
                          alt=""
                          className="h-14 w-14 rounded-lg object-cover"
                        />
                      ) : (
                        <span className="flex h-14 w-14 items-center justify-center rounded-lg bg-light-surface-container-low text-light-secondary">
                          <ChefHat className="h-6 w-6" aria-hidden="true" />
                        </span>
                      )}
                      <span className="min-w-0">
                        <span className="block truncate font-body text-label-lg text-light-on-surface">
                          {listing.food_name}
                        </span>
                        <span className="block font-body text-body-sm text-light-on-surface-variant">
                          {listing.category_label} · {listing.available_quantity} {listing.quantity_unit}
                        </span>
                      </span>
                    </label>
                  ))}
                </div>
              )}

              <label className="flex flex-col gap-2 font-body text-label-lg text-light-on-surface">
                Preferences (optional)
                <textarea
                  value={preferences}
                  onChange={(event) => setPreferences(event.target.value.slice(0, 500))}
                  maxLength={500}
                  rows={2}
                  placeholder="For example: vegetarian, mild flavors, or quick meals"
                  className="rounded-xl border border-light-outline-variant bg-light-surface px-4 py-3 font-body text-body-md text-light-on-surface outline-none focus:border-light-primary"
                />
              </label>

              <button
                type="submit"
                disabled={suggesting || selectedIds.length === 0}
                className="inline-flex w-fit items-center justify-center gap-2 rounded-full bg-light-primary px-5 py-2.5 font-body text-label-lg text-light-on-primary disabled:cursor-not-allowed disabled:opacity-60"
              >
                {suggesting ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                )}
                {suggesting ? 'Finding recipe ideas…' : 'Suggest recipes'}
              </button>
            </form>
          )}

          {view === 'discover' && sourceMessage && (
            <p
              role="status"
              className="rounded-lg bg-light-surface-container-low px-gutter-md py-3 font-body text-body-sm text-light-on-surface-variant"
            >
              {sourceMessage}
            </p>
          )}

          <p className="font-body text-body-sm text-light-on-surface-variant">
            Recipe ideas only; check ingredients and use your own judgment when preparing food.
            EcoBite does not provide nutrition or food-safety claims.
          </p>

          {displayedRecipes.length > 0 ? (
            <div className="grid gap-gutter-lg md:grid-cols-2 xl:grid-cols-3">
              {displayedRecipes.map((item) => {
                const recipe = view === 'saved' ? item.recipe : item;
                const savedItem = view === 'saved' ? item : null;
                const identity = recipeIdentity(recipe);
                return (
                  <RecipeCardView
                    key={savedItem?.id ?? identity}
                    recipe={recipe}
                    saved={Boolean(savedItem)}
                    busy={busyRecipe === identity}
                    onSave={() => handleSave(recipe)}
                    onDelete={() => handleDelete(savedItem)}
                  />
                );
              })}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-light-outline-variant p-gutter-xl text-center">
              <ChefHat className="mx-auto h-9 w-9 text-light-secondary" aria-hidden="true" />
              <p className="mt-3 font-body text-body-md text-light-on-surface-variant">
                {view === 'saved'
                  ? 'You have not saved any recipes yet.'
                  : sourceMessage
                    ? 'No recipe ideas are available for this selection.'
                    : 'Choose available food above to discover recipe ideas.'}
              </p>
            </div>
          )}
        </>
      )}
    </ConsumerLayout>
  );
}
