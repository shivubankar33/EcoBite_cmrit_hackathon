import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Navigation } from 'lucide-react';

const GOOGLE_MAPS_SCRIPT_ID = 'ecobite-google-maps';

function loadGoogleMaps(apiKey) {
  if (window.google?.maps) return Promise.resolve(window.google.maps);
  if (!apiKey) return Promise.reject(new Error('Google Maps API key is not configured.'));

  return new Promise((resolve, reject) => {
    const existing = document.getElementById(GOOGLE_MAPS_SCRIPT_ID);
    if (existing) {
      existing.addEventListener('load', () => resolve(window.google.maps), { once: true });
      existing.addEventListener('error', () => reject(new Error('Unable to load Google Maps.')), { once: true });
      return;
    }

    const script = document.createElement('script');
    script.id = GOOGLE_MAPS_SCRIPT_ID;
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}&libraries=geocoding`;
    script.async = true;
    script.defer = true;
    script.onload = () => resolve(window.google.maps);
    script.onerror = () => reject(new Error('Unable to load Google Maps.'));
    document.head.appendChild(script);
  });
}

export default function ProducerMap({ producers, coords, onLocationChange }) {
  const mapElement = useRef(null);
  const mapRef = useRef(null);
  const markersRef = useRef([]);
  const infoWindowRef = useRef(null);
  const [mapError, setMapError] = useState('');
  const [mapLoading, setMapLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [searchText, setSearchText] = useState('');
  const [searchError, setSearchError] = useState('');

  useEffect(() => {
    let cancelled = false;
    setMapError('');
    loadGoogleMaps(import.meta.env.VITE_GOOGLE_MAPS_API_KEY)
      .then((maps) => {
        if (cancelled || !mapElement.current) return;
        setMapLoading(false);
        const center = {
          lat: coords.lat ?? producers[0]?.latitude ?? 12.9716,
          lng: coords.lng ?? producers[0]?.longitude ?? 77.6412,
        };
        if (!mapRef.current) {
          mapRef.current = new maps.Map(mapElement.current, {
            center,
            zoom: 13,
            mapTypeControl: false,
            streetViewControl: false,
            fullscreenControl: true,
          });
          infoWindowRef.current = new maps.InfoWindow();
        } else {
          mapRef.current.panTo(center);
        }

        markersRef.current.forEach((marker) => marker.setMap(null));
        markersRef.current = [];
        producers.forEach((producer) => {
          const marker = new maps.Marker({
            map: mapRef.current,
            position: { lat: producer.latitude, lng: producer.longitude },
            title: producer.business_name,
          });
          marker.addListener('click', () => {
            setSelected(producer);
            mapRef.current.panTo(marker.getPosition());
          });
          markersRef.current.push(marker);
        });

        if (coords.lat != null && coords.lng != null) {
          const userMarker = new maps.Marker({
            map: mapRef.current,
            position: { lat: coords.lat, lng: coords.lng },
            icon: {
              path: maps.SymbolPath.CIRCLE,
              scale: 8,
              fillColor: '#1677ff',
              fillOpacity: 1,
              strokeColor: '#ffffff',
              strokeWeight: 2,
            },
            title: 'Your location',
          });
          markersRef.current.push(userMarker);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setMapLoading(false);
          setMapError(err.message);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [producers, coords.lat, coords.lng]);

  const handleAddressSearch = async (event) => {
    event.prevent?.();
    event.preventDefault();
    setSearchError('');
    if (!searchText.trim()) return;
    try {
      const maps = await loadGoogleMaps(import.meta.env.VITE_GOOGLE_MAPS_API_KEY);
      const geocoder = new maps.Geocoder();
      geocoder.geocode({ address: searchText.trim() }, (results, status) => {
        if (status !== 'OK' || !results?.length) {
          setSearchError('We could not find that location. Try a more specific address.');
          return;
        }
        const location = results[0].geometry.location;
        onLocationChange({
          lat: Number(location.lat().toFixed(6)),
          lng: Number(location.lng().toFixed(6)),
          label: results[0].formatted_address,
        });
      });
    } catch (err) {
      setSearchError(err.message);
    }
  };

  const openDirections = (producer) => {
    const origin =
      coords.lat != null && coords.lng != null
        ? `&origin=${coords.lat},${coords.lng}`
        : '';
    window.open(
      `https://www.google.com/maps/dir/?api=1${origin}&destination=${producer.latitude},${producer.longitude}`,
      '_blank',
      'noopener,noreferrer'
    );
  };

  if (mapError) {
    return (
      <div role="alert" className="h-[420px] rounded-xl border border-light-error/30 bg-light-error-container text-light-on-error-container p-gutter-lg flex items-center justify-center text-center">
        {mapError}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-gutter-md">
      <form onSubmit={handleAddressSearch} className="flex flex-col sm:flex-row gap-2">
        <input
          type="search"
          value={searchText}
          onChange={(event) => setSearchText(event.target.value)}
          placeholder="Search an address or neighborhood"
          aria-label="Search location"
          className="flex-1 px-3 py-2 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
        />
        <button type="submit" className="px-gutter-md py-2 rounded-lg bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
          Search Location
        </button>
      </form>
      {searchError && <p role="alert" className="font-body text-body-sm text-light-error">{searchError}</p>}
      {mapLoading && (
        <p className="font-body text-body-md text-light-on-surface-variant" role="status">
          Loading map…
        </p>
      )}
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_340px] gap-gutter-md">
        <div ref={mapElement} className="h-[420px] rounded-xl border border-light-outline-variant/40" aria-label="Google map of nearby producers" />
        <aside className="bg-light-surface-container-lowest rounded-xl border border-light-outline-variant/40 p-gutter-md min-h-[420px]">
          {selected ? (
            <div className="flex flex-col gap-gutter-sm">
              <p className="font-headline text-title-lg text-light-on-surface">{selected.business_name}</p>
              <p className="font-body text-body-sm text-light-on-surface-variant">{selected.address}</p>
              {selected.distance_km != null && (
                <p className="font-mono text-mono-sm text-light-secondary">{selected.distance_km} km away</p>
              )}
              <div className="flex flex-col gap-2 mt-1">
                {selected.listings.map((listing) => (
                  <Link key={listing.id} to={`/consumer/food/${listing.id}`} className="rounded-lg border border-light-outline-variant/50 p-3 hover:border-light-primary">
                    <span className="block font-headline text-title-sm text-light-on-surface">{listing.food_name}</span>
                    <span className="block font-mono text-mono-sm text-light-primary">₹{Number(listing.discounted_price).toFixed(0)}</span>
                  </Link>
                ))}
              </div>
              <button type="button" onClick={() => openDirections(selected)} className="mt-2 inline-flex items-center justify-center gap-2 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md">
                <Navigation className="w-4 h-4" aria-hidden="true" />
                Get Directions
              </button>
            </div>
          ) : (
            <p className="font-body text-body-md text-light-on-surface-variant">
              {producers.length === 0
                ? 'No nearby producers found within this radius.'
                : 'Select a map marker to view the producer and available listings.'}
            </p>
          )}
        </aside>
      </div>
    </div>
  );
}
