import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { LocateFixed, Search, SlidersHorizontal } from 'lucide-react';
import ConsumerLayout from '../components/consumer/ConsumerLayout';
import FoodListingCard from '../components/consumer/FoodListingCard';
import GoogleMapCanvas from '../components/maps/GoogleMapCanvas';
import { DEFAULT_MAP_CENTER } from '../config/maps';
import { useAuth } from '../context/AuthContext';
import {
  fetchConsumerHome,
  fetchConsumerListings,
  toggleConsumerFavourite,
} from '../services/consumerService';
import { FOOD_CATEGORIES } from '../services/producerService';

export default function ConsumerHomeMapPage({ mode = 'explore' }) {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const [coords, setCoords] = useState({ lat: null, lng: null });
  const [locationLabel, setLocationLabel] = useState('');

  const [filters, setFilters] = useState({
    q: searchParams.get('q') || '',
    category: searchParams.get('category') || 'all',
    max_price: searchParams.get('max_price') || '',
    min_discount: searchParams.get('min_discount') || '',
    max_distance_km: searchParams.get('max_distance_km') || '',
    pickup_availability: searchParams.get('pickup_availability') || 'all',
    sort: searchParams.get('sort') || 'latest',
  });

  const [homeData, setHomeData] = useState(null);
  const [exploreData, setExploreData] = useState({ listings: [], total: 0, categories: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const locParams =
        coords.lat !== null && coords.lng !== null ? { lat: coords.lat, lng: coords.lng } : {};

      if (mode === 'home') {
        const home = await fetchConsumerHome(locParams);
        setHomeData(home);
      } else {
        const query = {
          ...locParams,
          q: filters.q || undefined,
          category: filters.category || 'all',
          max_price: filters.max_price || undefined,
          min_discount: filters.min_discount || undefined,
          max_distance_km: filters.max_distance_km || undefined,
          pickup_availability: filters.pickup_availability || 'all',
          sort: filters.sort || 'latest',
        };
        const [listingsRes, homeRes] = await Promise.all([
          fetchConsumerListings(query),
          fetchConsumerHome(locParams),
        ]);
        setExploreData(listingsRes);
        setHomeData(homeRes);
      }
    } catch (err) {
      setError(err.message || 'Unable to load surplus food listings.');
    } finally {
      setLoading(false);
    }
  }, [coords.lat, coords.lng, filters, mode]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(6)),
          lng: Number(pos.coords.longitude.toFixed(6)),
        });
        setLocationLabel('Using your live GPS location');
      },
      () => {
        setError('Unable to access browser location. Add a saved location in Profile or clear distance filter.');
      }
    );
  };

  const handleToggleFavourite = async (producerId) => {
    try {
      await toggleConsumerFavourite(producerId);
      await loadData();
    } catch (err) {
      setError(err.message || 'Could not update favourite.');
    }
  };

  const updateFilter = (key, value) => {
    const next = { ...filters, [key]: value };
    setFilters(next);
    const params = {};
    Object.entries(next).forEach(([k, v]) => {
      if (v && v !== 'all' && v !== 'latest') {
        params[k] = v;
      }
    });
    setSearchParams(params, { replace: true });
  };

  const resetFilters = () => {
    setFilters({
      q: '',
      category: 'all',
      max_price: '',
      min_discount: '',
      max_distance_km: '',
      pickup_availability: 'all',
      sort: 'latest',
    });
    setSearchParams({}, { replace: true });
  };

  const categories =
    mode === 'home' ? homeData?.categories || [] : exploreData.categories || homeData?.categories || [];

  return (
    <ConsumerLayout
      title={mode === 'home' ? `Welcome back, ${user?.name}` : 'Explore Surplus Food Deals'}
      subtitle={
        locationLabel ||
        (exploreData.reference_location
          ? `Distances calculated from ${exploreData.reference_location.label}`
          : 'Live verified surplus meals from local bakeries, cafés, markets, and kitchens.')
      }
      actions={
        <button
          type="button"
          onClick={handleUseCurrentLocation}
          className="inline-flex items-center gap-gutter-xs px-gutter-md py-2 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md hover:opacity-90"
        >
          <LocateFixed className="w-4 h-4" aria-hidden="true" />
          <span>Use My Location</span>
        </button>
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

      {/* Consumer Impact & Activity Summary Cards */}
      {homeData && (
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
          <div className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]">
            <p className="font-body text-label-md text-light-on-surface-variant">Available Deals</p>
            <p className="font-mono text-headline-lg text-light-primary mt-1">
              {mode === 'home' ? homeData.latest_listings.length : exploreData.total}
            </p>
          </div>
          <Link
            to="/consumer/reservations"
            className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] hover:border-light-secondary transition-colors"
          >
            <p className="font-body text-label-md text-light-on-surface-variant">Active Reservations</p>
            <p className="font-mono text-headline-lg text-light-secondary mt-1">
              {homeData.active_reservations_count}
            </p>
          </Link>
          <Link
            to="/consumer/carbon"
            className="bg-light-primary text-light-on-primary rounded-xl p-gutter-lg shadow-[0_8px_24px_-6px_rgba(1,45,29,0.16)]"
          >
            <p className="font-body text-label-md text-light-on-primary-container">
              Your Estimated CO₂e Savings
            </p>
            <p className="font-mono text-headline-lg mt-1">
              {Number(homeData.total_co2e_saved_kg).toFixed(2)} kg
            </p>
          </Link>
        </section>
      )}

      {/* Category Quick Pills */}
      {categories.length > 0 && (
        <section className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => updateFilter('category', 'all')}
            className={`px-3.5 py-1.5 rounded-full font-body text-label-md transition-colors ${
              filters.category === 'all'
                ? 'bg-light-primary text-light-on-primary'
                : 'bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant/60 hover:text-light-primary'
            }`}
          >
            All Categories
          </button>
          {categories.map((cat) =>
            mode === 'home' ? (
              <Link
                key={cat.category}
                to={`/explore?category=${cat.category}`}
                className="px-3.5 py-1.5 rounded-full bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant/60 font-body text-label-md hover:border-light-primary hover:text-light-primary"
              >
                {cat.label} ({cat.active_listings_count})
              </Link>
            ) : (
              <button
                key={cat.category}
                type="button"
                onClick={() => updateFilter('category', cat.category)}
                className={`px-3.5 py-1.5 rounded-full font-body text-label-md transition-colors ${
                  filters.category === cat.category
                    ? 'bg-light-primary text-light-on-primary'
                    : 'bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant/60 hover:text-light-primary'
                }`}
              >
                {cat.label} ({cat.active_listings_count})
              </button>
            )
          )}
        </section>
      )}

      {mode === 'home' && homeData ? (
        <div className="flex flex-col gap-gutter-xl">
          {/* Nearby Surplus Food */}
          <section className="flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between">
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Nearby Surplus Food
              </h2>
              <Link to="/consumer/nearby" className="font-body text-label-lg text-light-secondary hover:underline">
                View Nearby Deals
              </Link>
            </div>
            {homeData.nearby_listings.length === 0 ? (
              <p className="font-body text-body-md text-light-on-surface-variant">
                No active surplus listings available right now. Check back soon!
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
                {homeData.nearby_listings.map((item) => (
                  <FoodListingCard
                    key={`near-${item.id}`}
                    item={item}
                    onToggleFavourite={handleToggleFavourite}
                  />
                ))}
              </div>
            )}
          </section>

          {/* Top Discounts */}
          {homeData.top_discount_listings.length > 0 && (
            <section className="flex flex-col gap-gutter-md">
              <div className="flex items-center justify-between">
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Top Discounts Today
                </h2>
                <Link
                  to="/explore?sort=discount"
                  className="font-body text-label-lg text-light-secondary hover:underline"
                >
                  Explore All Discounts
                </Link>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
                {homeData.top_discount_listings.map((item) => (
                  <FoodListingCard
                    key={`disc-${item.id}`}
                    item={item}
                    onToggleFavourite={handleToggleFavourite}
                  />
                ))}
              </div>
            </section>
          )}

          {/* Latest Listings */}
          {homeData.latest_listings.length > 0 && (
            <section className="flex flex-col gap-gutter-md">
              <div className="flex items-center justify-between">
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Latest Listings
                </h2>
                <Link to="/explore" className="font-body text-label-lg text-light-secondary hover:underline">
                  Search &amp; Filter All
                </Link>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
                {homeData.latest_listings.map((item) => (
                  <FoodListingCard
                    key={`latest-${item.id}`}
                    item={item}
                    onToggleFavourite={handleToggleFavourite}
                  />
                ))}
              </div>
            </section>
          )}
        </div>
      ) : (
        <>
          {/* Search & Multi-Faceted Filter Bar */}
          <section className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between gap-gutter-sm">
              <div className="flex items-center gap-gutter-xs">
                <SlidersHorizontal className="w-4 h-4 text-light-primary" aria-hidden="true" />
                <h2 className="font-headline text-title-lg text-light-on-surface">
                  Search &amp; Filter Surplus Deals
                </h2>
              </div>
              <button
                type="button"
                onClick={resetFilters}
                className="font-body text-label-md text-light-secondary hover:underline"
              >
                Reset Filters
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-gutter-sm">
              <div className="relative lg:col-span-2">
                <Search
                  className="w-4 h-4 text-light-outline absolute left-3 top-1/2 -translate-y-1/2"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  aria-label="Search by food name"
                  placeholder="Search by food name or store…"
                  value={filters.q}
                  onChange={(e) => updateFilter('q', e.target.value)}
                  className="w-full pl-9 pr-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
                />
              </div>

              <select
                aria-label="Filter by category"
                value={filters.category}
                onChange={(e) => updateFilter('category', e.target.value)}
                className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              >
                <option value="all">All Categories</option>
                {FOOD_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>

              <input
                type="number"
                min="0"
                aria-label="Maximum price"
                placeholder="Max price (₹)"
                value={filters.max_price}
                onChange={(e) => updateFilter('max_price', e.target.value)}
                className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-sm"
              />

              <select
                aria-label="Minimum discount"
                value={filters.min_discount}
                onChange={(e) => updateFilter('min_discount', e.target.value)}
                className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              >
                <option value="">Any Discount</option>
                <option value="20">20%+ Off</option>
                <option value="40">40%+ Off</option>
                <option value="50">50%+ Off</option>
                <option value="60">60%+ Off</option>
              </select>

              <select
                aria-label="Filter by pickup availability"
                value={filters.pickup_availability}
                onChange={(e) => updateFilter('pickup_availability', e.target.value)}
                className="px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              >
                <option value="all">Any Pickup Time</option>
                <option value="now">Pickup Available Now</option>
                <option value="today">Today (Next 24h)</option>
                <option value="upcoming">Upcoming Later</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center gap-gutter-sm">
              <select
                aria-label="Filter by distance"
                value={filters.max_distance_km}
                onChange={(e) => updateFilter('max_distance_km', e.target.value)}
                className="px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              >
                <option value="">Any Distance</option>
                <option value="1">Within 1 km</option>
                <option value="3">Within 3 km</option>
                <option value="5">Within 5 km</option>
                <option value="10">Within 10 km</option>
              </select>

              <select
                aria-label="Sort listings"
                value={filters.sort}
                onChange={(e) => updateFilter('sort', e.target.value)}
                className="px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              >
                <option value="latest">Sort: Latest</option>
                <option value="discount">Sort: Highest Discount</option>
                <option value="price_asc">Sort: Lowest Price</option>
                <option value="distance">Sort: Nearest First</option>
              </select>
            </div>
          </section>

          {/* Results Grid */}
          <GoogleMapCanvas
            center={
              coords.lat !== null && coords.lng !== null
                ? { lat: coords.lat, lng: coords.lng }
                : exploreData.reference_location
                  ? {
                      lat: Number(exploreData.reference_location.latitude),
                      lng: Number(exploreData.reference_location.longitude),
                    }
                  : DEFAULT_MAP_CENTER
            }
            heightClass="h-64 sm:h-72"
            title="EcoBite Area Map"
            subtitle="Interactive Google Map canvas (Maps JavaScript API)"
          />

          {loading ? (
            <p className="font-body text-body-md text-light-on-surface-variant">
              Loading fresh surplus deals…
            </p>
          ) : exploreData.listings.length === 0 ? (
            <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 text-center flex flex-col items-center gap-gutter-sm">
              <p className="font-headline text-title-lg text-light-on-surface">
                No matching surplus food deals found
              </p>
              <p className="font-body text-body-md text-light-on-surface-variant">
                Try clearing your filters or check back as local partners publish new boxes.
              </p>
              <button
                type="button"
                onClick={resetFilters}
                className="px-gutter-lg py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
              >
                Show All Available Deals
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
              {exploreData.listings.map((item) => (
                <FoodListingCard
                  key={item.id}
                  item={item}
                  onToggleFavourite={handleToggleFavourite}
                />
              ))}
            </div>
          )}
        </>
      )}
    </ConsumerLayout>
  );
}
