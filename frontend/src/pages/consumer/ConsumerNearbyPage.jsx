import { useCallback, useEffect, useState } from 'react';
import { List, LocateFixed, Map, MapPin } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import FoodListingCard from '../../components/consumer/FoodListingCard';
import ProducerMap from '../../components/consumer/ProducerMap';
import { useAuth } from '../../context/AuthContext';
import {
  fetchConsumerListings,
  fetchNearbyProducers,
  toggleConsumerFavourite,
} from '../../services/consumerService';

export default function ConsumerNearbyPage() {
  const { user } = useAuth();
  const firstSavedLocation = user?.consumer_profile?.saved_locations?.find(
    (loc) => loc.latitude != null && loc.longitude != null
  );
  const [coords, setCoords] = useState(
    firstSavedLocation
      ? {
          lat: Number(firstSavedLocation.latitude),
          lng: Number(firstSavedLocation.longitude),
          label: firstSavedLocation.label,
        }
      : { lat: null, lng: null, label: '' }
  );
  const [radiusKm, setRadiusKm] = useState('');
  const [data, setData] = useState({ listings: [], reference_location: null });
  const [mapData, setMapData] = useState({ producers: [], total: 0 });
  const [viewMode, setViewMode] = useState('list');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadNearby = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {
        sort: 'distance',
        ...(coords.lat !== null && coords.lng !== null ? { lat: coords.lat, lng: coords.lng } : {}),
        ...(radiusKm ? { max_distance_km: radiusKm } : {}),
      };
      const res = await fetchConsumerListings(params);
      setData(res);
    } catch (err) {
      setError(err.message || 'Unable to load nearby deals.');
    } finally {
      setLoading(false);
    }
  }, [coords.lat, coords.lng, radiusKm]);

  useEffect(() => {
    loadNearby();
  }, [loadNearby]);

  useEffect(() => {
    if (coords.lat === null || coords.lng === null) {
      setMapData({ producers: [], total: 0 });
      return;
    }
    let cancelled = false;
    fetchNearbyProducers({
      lat: coords.lat,
      lng: coords.lng,
      radiusKm: radiusKm ? Number(radiusKm) : 10,
    })
      .then((result) => {
        if (!cancelled) setMapData(result);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Unable to load nearby map producers.');
      });
    return () => {
      cancelled = true;
    };
  }, [coords.lat, coords.lng, radiusKm]);

  const handleUseLocation = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(6)),
          lng: Number(pos.coords.longitude.toFixed(6)),
          label: 'Using your live GPS location',
        });
      },
      () => setError('Location permission denied. Select a saved location or view all deals.')
    );
  };

  const handleToggleFav = async (producerId) => {
    try {
      await toggleConsumerFavourite(producerId);
      await loadNearby();
    } catch (err) {
      setError(err.message || 'Could not update favourite.');
    }
  };

  const savedLocations = user?.consumer_profile?.saved_locations || [];

  return (
    <ConsumerLayout
      title="Nearby Deals"
      subtitle={
        data.reference_location
          ? `Sorted by distance from ${data.reference_location.label}`
          : 'Share your browser location or add coordinates to a saved neighborhood to sort deals by distance.'
      }
      actions={
        <div className="flex flex-wrap items-center gap-gutter-sm">
          <div className="inline-flex rounded-full border border-light-outline-variant bg-light-surface-container-lowest p-1">
            <button
              type="button"
              onClick={() => setViewMode('list')}
              className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-full font-body text-label-md ${
                viewMode === 'list'
                  ? 'bg-light-primary text-light-on-primary'
                  : 'text-light-on-surface-variant'
              }`}
              aria-pressed={viewMode === 'list'}
            >
              <List className="w-4 h-4" aria-hidden="true" />
              List
            </button>
            <button
              type="button"
              onClick={() => setViewMode('map')}
              className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-full font-body text-label-md ${
                viewMode === 'map'
                  ? 'bg-light-primary text-light-on-primary'
                  : 'text-light-on-surface-variant'
              }`}
              aria-pressed={viewMode === 'map'}
            >
              <Map className="w-4 h-4" aria-hidden="true" />
              Map
            </button>
          </div>
          <select
            aria-label="Distance radius"
            value={radiusKm}
            onChange={(e) => setRadiusKm(e.target.value)}
            className="px-3.5 py-2 rounded-full border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md"
          >
            <option value="">All Distances</option>
            <option value="1">Within 1 km</option>
            <option value="3">Within 3 km</option>
            <option value="5">Within 5 km</option>
            <option value="15">Within 15 km</option>
          </select>

          <button
            type="button"
            onClick={handleUseLocation}
            className="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
          >
            <LocateFixed className="w-4 h-4" aria-hidden="true" />
            <span>Use My Location</span>
          </button>
        </div>
      }
    >
      {error && (
        <div
          role="alert"
          className="rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
        >
          {error}
        </div>
      )}

      {savedLocations.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-body text-label-md text-light-on-surface-variant">
            Saved neighborhoods:
          </span>
          {savedLocations.map((loc, idx) => (
            <button
              key={`${loc.label}-${idx}`}
              type="button"
              onClick={() => {
                if (loc.latitude != null && loc.longitude != null) {
                  setCoords({
                    lat: Number(loc.latitude),
                    lng: Number(loc.longitude),
                    label: loc.label,
                  });
                }
              }}
              className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-sm text-light-on-surface"
            >
              <MapPin className="w-3 h-3 text-light-secondary" aria-hidden="true" />
              <span>{loc.label}</span>
            </button>
          ))}
        </div>
      )}

      {viewMode === 'map' ? (
        <ProducerMap
          producers={mapData.producers}
          coords={coords}
          onLocationChange={(location) => setCoords(location)}
        />
      ) : loading ? (
        <p className="font-body text-body-md text-light-on-surface-variant">
          Finding nearby surplus deals…
        </p>
      ) : data.listings.length === 0 ? (
        <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 text-center">
          <p className="font-headline text-title-lg text-light-on-surface">
            No nearby deals found within this radius
          </p>
          <p className="font-body text-body-md text-light-on-surface-variant mt-1">
            Expand the distance radius or clear location filtering to see all active stores.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
          {data.listings.map((item) => (
            <FoodListingCard
              key={item.id}
              item={item}
              onToggleFavourite={handleToggleFav}
            />
          ))}
        </div>
      )}
    </ConsumerLayout>
  );
}
