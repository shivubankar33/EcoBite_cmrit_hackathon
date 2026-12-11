import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { HeartOff, MapPin, Store } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import {
  fetchConsumerFavourites,
  toggleConsumerFavourite,
} from '../../services/consumerService';

export default function ConsumerFavouritesPage() {
  const [favourites, setFavourites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadFavs = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchConsumerFavourites();
      setFavourites(data);
    } catch (err) {
      setError(err.message || 'Unable to load favourite stores.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFavs();
  }, [loadFavs]);

  const handleRemove = async (producerId) => {
    try {
      await toggleConsumerFavourite(producerId);
      await loadFavs();
    } catch (err) {
      setError(err.message || 'Unable to remove favourite.');
    }
  };

  return (
    <ConsumerLayout
      title="Favourite Food Businesses"
      subtitle="Keep track of your preferred local bakeries, cafés, markets, and kitchens."
    >
      {error && (
        <div
          role="alert"
          className="rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
        >
          {error}
        </div>
      )}

      {loading ? (
        <p className="font-body text-body-md text-light-on-surface-variant">
          Loading favourite stores…
        </p>
      ) : favourites.length === 0 ? (
        <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 text-center flex flex-col items-center gap-gutter-sm">
          <p className="font-headline text-title-lg text-light-on-surface">
            No favourite producers saved yet
          </p>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Tap the heart icon on any deal card or store page to save it here.
          </p>
          <Link
            to="/explore"
            className="px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
          >
            Discover Local Stores
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
          {favourites.map((fav) => (
            <article
              key={fav.producer_id}
              className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col justify-between gap-gutter-md"
            >
              <div className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-sm capitalize">
                    <Store className="w-3.5 h-3.5" aria-hidden="true" />
                    {fav.business_type}
                  </span>
                  <span className="font-mono text-label-md text-light-secondary">
                    {fav.active_listings_count} active deal(s)
                  </span>
                </div>

                <h2 className="font-headline text-headline-sm text-light-on-surface mt-2">
                  {fav.business_name}
                </h2>
                <p className="inline-flex items-start gap-1 font-body text-body-sm text-light-on-surface-variant">
                  <MapPin className="w-4 h-4 shrink-0 mt-0.5 text-light-outline" aria-hidden="true" />
                  <span>{fav.address}</span>
                </p>
              </div>

              <div className="flex items-center justify-between gap-2 pt-gutter-sm border-t border-light-outline-variant/40">
                <Link
                  to={`/explore?q=${encodeURIComponent(fav.business_name)}`}
                  className="px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
                >
                  View Deals
                </Link>
                <button
                  type="button"
                  onClick={() => handleRemove(fav.producer_id)}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-full bg-light-surface-container-low text-light-error font-body text-label-sm hover:bg-light-error-container"
                >
                  <HeartOff className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Remove</span>
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </ConsumerLayout>
  );
}
