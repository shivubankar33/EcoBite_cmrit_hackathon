import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  CheckCircle2,
  ClipboardList,
  Edit3,
  LayoutDashboard,
  Leaf,
  PlusCircle,
  QrCode,
  Sparkles,
  Store,
  Trash2,
} from 'lucide-react';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import FoodListingForm from '../components/producer/FoodListingForm';
import { useAuth } from '../context/AuthContext';
import { getFoodImageUrl, handleFoodImageError } from '../utils/foodImage';
import {
  approveDraftListing,
  deleteFoodListing,
  fetchProducerAnalytics,
  fetchProducerListings,
  fetchProducerNotifications,
  fetchProducerOverview,
  fetchProducerReservations,
  markAllNotificationsRead,
  markNotificationRead,
  verifyPickupCode,
} from '../services/producerService';

const NAV_SECTIONS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'add_food', label: 'Add Surplus Food', icon: PlusCircle },
  { id: 'listings', label: 'My Listings', icon: ClipboardList },
  { id: 'reservations', label: 'Reservations', icon: CheckCircle2 },
  { id: 'pickup', label: 'Pickup Verification', icon: QrCode },
  { id: 'sales', label: 'Sales Analytics', icon: BarChart3 },
  { id: 'impact', label: 'Environmental Impact', icon: Leaf },
  { id: 'profile', label: 'Business Profile', icon: Store },
  { id: 'notifications', label: 'Notifications', icon: Bell },
];

const LISTING_FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'active', label: 'Active' },
  { id: 'reserved', label: 'Reserved' },
  { id: 'sold_out', label: 'Sold Out' },
  { id: 'expired', label: 'Expired' },
  { id: 'draft', label: 'AI Drafts' },
];

const STATUS_BADGE_CLASSES = {
  active: 'bg-light-secondary-container text-light-on-secondary-container',
  draft: 'bg-light-surface-container-high text-light-primary border border-light-outline-variant',
  sold_out: 'bg-light-primary text-light-on-primary',
  expired: 'bg-light-error-container text-light-on-error-container',
  cancelled: 'bg-light-surface-container text-light-on-surface-variant',
};

const BUSINESS_TYPES = [
  { value: 'bakery', label: 'Bakery' },
  { value: 'cafe', label: 'Café & Bistro' },
  { value: 'restaurant', label: 'Restaurant' },
  { value: 'grocery', label: 'Grocery Store' },
  { value: 'supermarket', label: 'Supermarket' },
  { value: 'other', label: 'Other Food Business' },
];

function formatDateTime(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function ProducerPickupAnalyticsDashboard() {
  const { user, updateProfile } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab');
  const [activeSection, setActiveSection] = useState(
    NAV_SECTIONS.some((s) => s.id === initialTab) ? initialTab : 'overview'
  );

  const [overview, setOverview] = useState(null);
  const [listingsData, setListingsData] = useState({ listings: [], counts: {} });
  const [listingFilter, setListingFilter] = useState('all');
  const [editingListing, setEditingListing] = useState(null);

  const [reservations, setReservations] = useState([]);
  const [reservationFilter, setReservationFilter] = useState('all');

  const [analytics, setAnalytics] = useState(null);
  const [notifications, setNotifications] = useState([]);

  const [pickupInput, setPickupInput] = useState({ pickup_code: '' });
  const [pickupResult, setPickupResult] = useState(null);

  const [bizForm, setBizForm] = useState({
    name: user?.name || '',
    phone: user?.phone || '',
    business_name: user?.producer_profile?.business_name || '',
    business_type: user?.producer_profile?.business_type || 'bakery',
    address: user?.producer_profile?.address || '',
  });

  const [banner, setBanner] = useState({ type: '', message: '' });
  const [loading, setLoading] = useState(false);

  const switchSection = (sectionId) => {
    setActiveSection(sectionId);
    setSearchParams({ tab: sectionId }, { replace: true });
    setBanner({ type: '', message: '' });
  };

  const loadAllProducerData = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, ls, rs, an, nf] = await Promise.all([
        fetchProducerOverview(),
        fetchProducerListings(listingFilter),
        fetchProducerReservations(reservationFilter),
        fetchProducerAnalytics(),
        fetchProducerNotifications(),
      ]);
      setOverview(ov);
      setListingsData(ls);
      setReservations(rs);
      setAnalytics(an);
      setNotifications(nf);
    } catch (err) {
      setBanner({
        type: 'error',
        message: err.message || 'Unable to load producer dashboard data.',
      });
    } finally {
      setLoading(false);
    }
  }, [listingFilter, reservationFilter]);

  useEffect(() => {
    loadAllProducerData();
  }, [loadAllProducerData]);

  useEffect(() => {
    setBizForm({
      name: user?.name || '',
      phone: user?.phone || '',
      business_name: user?.producer_profile?.business_name || '',
      business_type: user?.producer_profile?.business_type || 'bakery',
      address: user?.producer_profile?.address || '',
    });
  }, [user]);

  const handleListingSaved = async (saved, actionType) => {
    setEditingListing(null);
    const messages = {
      published: `"${saved.food_name}" published and live for nearby consumers.`,
      drafted: `"${saved.food_name}" saved as a draft.`,
      ai_draft: `AI draft "${saved.food_name}" created. Review and approve to publish.`,
      updated: `"${saved.food_name}" updated successfully.`,
    };
    setBanner({ type: 'success', message: messages[actionType] || 'Listing saved.' });
    await loadAllProducerData();
    if (actionType !== 'updated') {
      switchSection('listings');
      setListingFilter(actionType === 'published' ? 'all' : 'draft');
    }
  };

  const handleApproveDraft = async (listing) => {
    setBanner({ type: '', message: '' });
    try {
      const approved = await approveDraftListing(listing.id);
      setBanner({
        type: 'success',
        message: `Draft "${approved.food_name}" approved and published!`,
      });
      if (listingFilter === 'draft') {
        setListingFilter('active');
      }
      await loadAllProducerData();
    } catch (err) {
      setBanner({
        type: 'error',
        message: err.message || 'Cannot approve draft. Check expiry and quantity.',
      });
    }
  };

  const handleDeleteListing = async (listing) => {
    setBanner({ type: '', message: '' });
    try {
      await deleteFoodListing(listing.id);
      setBanner({ type: 'success', message: `Deleted "${listing.food_name}".` });
      await loadAllProducerData();
    } catch (err) {
      setBanner({
        type: 'error',
        message: err.message || 'Unable to delete this listing.',
      });
    }
  };

  const handleVerifyPickup = async (e) => {
    e.preventDefault();
    setBanner({ type: '', message: '' });
    setPickupResult(null);

    const payload = {};
    if (pickupInput.pickup_code.trim()) {
      payload.pickup_code = pickupInput.pickup_code.trim();
    } else {
      setBanner({
        type: 'error',
        message: 'Enter the pickup token or open the camera scanner.',
      });
      return;
    }

    try {
      const result = await verifyPickupCode(payload);
      setPickupResult(result);
      setPickupInput({ pickup_code: '' });
      setBanner({ type: 'success', message: result.message });
      await loadAllProducerData();
    } catch (err) {
      setBanner({ type: 'error', message: err.message || 'Pickup verification failed.' });
    }
  };

  const handleSaveBusinessProfile = async (e) => {
    e.preventDefault();
    setBanner({ type: '', message: '' });
    try {
      await updateProfile({
        name: bizForm.name.trim(),
        phone: bizForm.phone.trim(),
        business_name: bizForm.business_name.trim(),
        business_type: bizForm.business_type,
        address: bizForm.address.trim(),
      });
      setBanner({ type: 'success', message: 'Business profile updated.' });
      await loadAllProducerData();
    } catch (err) {
      setBanner({ type: 'error', message: err.message || 'Failed to update business profile.' });
    }
  };

  const handleMarkNotificationRead = async (id) => {
    try {
      await markNotificationRead(id);
      await loadAllProducerData();
    } catch (err) {
      setBanner({ type: 'error', message: err.message || 'Failed to update notification.' });
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await markAllNotificationsRead();
      await loadAllProducerData();
    } catch (err) {
      setBanner({ type: 'error', message: err.message || 'Failed to mark notifications read.' });
    }
  };

  const verificationStatus =
    overview?.verification_status || user?.producer_profile?.verification_status || 'pending';
  const unreadCount = overview?.unread_notifications ?? notifications.filter((n) => !n.read_status).length;
  const counts = listingsData.counts || {};

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      <main className="flex-1 max-w-7xl w-full mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-lg">
        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-gutter-md pb-gutter-md border-b border-light-outline-variant/50">
          <div className="flex flex-col gap-gutter-xs">
            <div className="flex flex-wrap items-center gap-gutter-sm">
              <span className="inline-flex items-center gap-gutter-xs px-gutter-md py-1 rounded-full bg-light-primary text-light-on-primary font-body text-label-md">
                <Store className="w-4 h-4" aria-hidden="true" />
                <span>Producer Portal</span>
              </span>
              <span className="px-gutter-md py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md capitalize">
                Verification: {verificationStatus}
              </span>
            </div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">
              {overview?.business_name || user?.producer_profile?.business_name || user?.name}
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              {(overview?.business_type || user?.producer_profile?.business_type || '').toUpperCase()} ·{' '}
              {overview?.address || user?.producer_profile?.address}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-gutter-sm">
            <button
              type="button"
              onClick={() => switchSection('add_food')}
              className="inline-flex items-center gap-gutter-xs px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container transition-colors"
            >
              <PlusCircle className="w-4 h-4" aria-hidden="true" />
              <span>Add Surplus Food</span>
            </button>
            <Link
              to="/producer/add-food"
              className="inline-flex items-center justify-center px-gutter-md py-2.5 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container-low"
            >
              Full-Page Form
            </Link>
          </div>
        </header>

        {banner.message && (
          <div
            role={banner.type === 'error' ? 'alert' : 'status'}
            className={`rounded-lg px-gutter-md py-3 font-body text-body-sm border ${
              banner.type === 'error'
                ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
                : 'bg-light-secondary-container/60 text-light-on-secondary-container border-light-secondary/30'
            }`}
          >
            {banner.message}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-start">
          {/* Stitch 9-Section Sidebar Navigation */}
          <aside className="lg:col-span-3 bg-light-surface-container-lowest rounded-xl p-gutter-sm border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex lg:flex-col gap-1 overflow-x-auto">
            {NAV_SECTIONS.map((sec) => {
              const Icon = sec.icon;
              const isActive = activeSection === sec.id;
              return (
                <button
                  key={sec.id}
                  type="button"
                  onClick={() => switchSection(sec.id)}
                  className={`flex items-center justify-between gap-gutter-sm px-gutter-md py-2.5 rounded-lg font-body text-label-lg whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-light-primary text-light-on-primary'
                      : 'text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-primary'
                  }`}
                >
                  <span className="flex items-center gap-gutter-sm">
                    <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>{sec.label}</span>
                  </span>
                  {sec.id === 'notifications' && unreadCount > 0 && (
                    <span
                      className={`px-2 py-0.5 rounded-full font-mono text-mono-sm ${
                        isActive
                          ? 'bg-light-secondary-container text-light-on-secondary-container'
                          : 'bg-light-primary text-light-on-primary'
                      }`}
                    >
                      {unreadCount}
                    </span>
                  )}
                  {sec.id === 'listings' && counts.draft > 0 && (
                    <span className="px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-mono text-mono-sm">
                      {counts.draft} draft
                    </span>
                  )}
                </button>
              );
            })}
          </aside>

          {/* Active Section Workspace */}
          <section className="lg:col-span-9 flex flex-col gap-gutter-lg">
            {/* 1. OVERVIEW */}
            {activeSection === 'overview' && (
              <div className="flex flex-col gap-gutter-lg">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-gutter-md">
                  {[
                    { label: 'Active Listings', value: overview?.active_listings ?? 0 },
                    { label: 'AI / Saved Drafts', value: overview?.draft_listings ?? 0 },
                    { label: 'Pending Pickups', value: overview?.pending_pickups ?? 0 },
                    { label: 'Completed Pickups', value: overview?.redeemed_pickups ?? 0 },
                    {
                      label: 'Recovered Revenue',
                      value: `₹${Number(overview?.recovered_revenue ?? 0).toFixed(0)}`,
                    },
                    { label: 'Reserved Listings', value: overview?.reserved_listings ?? 0 },
                    { label: 'Sold-Out Listings', value: overview?.sold_out_listings ?? 0 },
                    { label: 'Expired Listings', value: overview?.expired_listings ?? 0 },
                    {
                      label: 'CO₂e Avoided',
                      value: `${Number(overview?.estimated_co2e_kg ?? 0).toFixed(2)} kg`,
                    },
                  ].map((stat) => (
                    <div
                      key={stat.label}
                      className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]"
                    >
                      <p className="font-body text-label-md text-light-on-surface-variant">
                        {stat.label}
                      </p>
                      <p className="font-mono text-headline-md text-light-primary mt-1 tabular-nums">
                        {stat.value}
                      </p>
                    </div>
                  ))}
                </div>

                <div className="bg-light-primary text-light-on-primary rounded-xl p-gutter-xl shadow-[0_8px_28px_-6px_rgba(1,45,29,0.18)] flex flex-wrap items-center justify-between gap-gutter-md">
                  <div className="flex flex-col gap-gutter-xs max-w-xl">
                    <h2 className="font-headline text-headline-md">
                      Turn today&apos;s surplus into verified meals &amp; carbon savings
                    </h2>
                    <p className="font-body text-body-md text-light-on-primary-container">
                      Add new surplus deals manually or upload a food photo to create an AI-assisted
                      draft for review and approval.
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-gutter-sm">
                    <button
                      type="button"
                      onClick={() => switchSection('add_food')}
                      className="px-gutter-lg py-2.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-lg"
                    >
                      Add Surplus Food
                    </button>
                    <button
                      type="button"
                      onClick={() => switchSection('pickup')}
                      className="px-gutter-lg py-2.5 rounded-full bg-light-primary-container text-light-on-primary font-body text-label-lg"
                    >
                      Verify Pickup
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* 2. ADD SURPLUS FOOD */}
            {activeSection === 'add_food' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                <div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    Add Surplus Food Listing
                  </h2>
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    Upload food photography to cloud storage, set pickup windows and expiry, and
                    publish directly or save an AI draft for approval.
                  </p>
                </div>
                <FoodListingForm onSuccess={handleListingSaved} />
              </div>
            )}

            {/* 3. MY LISTINGS */}
            {activeSection === 'listings' && (
              <div className="flex flex-col gap-gutter-md">
                {editingListing && (
                  <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border-2 border-light-secondary shadow-[0_8px_28px_-6px_rgba(1,45,29,0.12)] flex flex-col gap-gutter-md">
                    <h2 className="font-headline text-headline-md text-light-on-surface">
                      Edit Listing: {editingListing.food_name}
                    </h2>
                    <FoodListingForm
                      initialListing={editingListing}
                      onSuccess={handleListingSaved}
                      onCancel={() => setEditingListing(null)}
                    />
                  </div>
                )}

                <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                  <div className="flex flex-wrap items-center justify-between gap-gutter-md">
                    <h2 className="font-headline text-headline-md text-light-on-surface">
                      My Surplus Listings
                    </h2>
                    <div className="flex flex-wrap gap-gutter-xs" role="tablist">
                      {LISTING_FILTERS.map((f) => (
                        <button
                          key={f.id}
                          type="button"
                          onClick={() => setListingFilter(f.id)}
                          className={`px-gutter-md py-1.5 rounded-full font-body text-label-md transition-colors ${
                            listingFilter === f.id
                              ? 'bg-light-primary text-light-on-primary'
                              : 'bg-light-surface-container-low text-light-on-surface-variant hover:text-light-primary'
                          }`}
                        >
                          {f.label} ({counts[f.id] ?? 0})
                        </button>
                      ))}
                    </div>
                  </div>

                  {loading && listingsData.listings.length === 0 ? (
                    <p className="font-body text-body-md text-light-on-surface-variant">
                      Loading listings…
                    </p>
                  ) : listingsData.listings.length === 0 ? (
                    <div className="rounded-lg p-gutter-lg bg-light-surface-container-low border border-light-outline-variant/40 flex flex-col items-start gap-gutter-sm">
                      <p className="font-body text-body-md text-light-on-surface-variant">
                        No listings match this filter yet.
                      </p>
                      <button
                        type="button"
                        onClick={() => switchSection('add_food')}
                        className="px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
                      >
                        Create Your First Listing
                      </button>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
                      {listingsData.listings.map((item) => (
                        <article
                          key={item.id}
                          className="rounded-xl overflow-hidden bg-light-surface-container-low border border-light-outline-variant/40 flex flex-col justify-between"
                        >
                          <div>
                            <div className="relative h-44 bg-light-surface-container">
                              <img
                                src={getFoodImageUrl(item.image_url, item.category)}
                                onError={(e) => handleFoodImageError(e, item.category)}
                                alt={item.food_name}
                                className="w-full h-full object-cover"
                              />
                              <span
                                className={`absolute top-3 left-3 px-3 py-1 rounded-full font-body text-label-sm capitalize ${
                                  STATUS_BADGE_CLASSES[item.status] || STATUS_BADGE_CLASSES.active
                                }`}
                              >
                                {item.status.replace('_', ' ')}
                              </span>
                              <span className="absolute top-3 right-3 px-2.5 py-1 rounded-full bg-light-surface-container-lowest/95 text-light-primary font-mono text-mono-sm">
                                -{item.discount_percent}%
                              </span>
                            </div>

                            <div className="p-gutter-md flex flex-col gap-gutter-xs">
                              <div className="flex items-start justify-between gap-2">
                                <div>
                                  <p className="font-body text-label-sm text-light-secondary">
                                    {item.category_label}
                                  </p>
                                  <h3 className="font-headline text-title-lg text-light-on-surface">
                                    {item.food_name}
                                  </h3>
                                </div>
                                <div className="text-right">
                                  <p className="font-mono text-title-md text-light-primary">
                                    ₹{Number(item.discounted_price).toFixed(2)}
                                  </p>
                                  <p className="font-mono text-mono-sm text-light-on-surface-variant line-through">
                                    ₹{Number(item.original_price).toFixed(2)}
                                  </p>
                                </div>
                              </div>

                              {item.description && (
                                <p className="font-body text-body-sm text-light-on-surface-variant">
                                  {item.description}
                                </p>
                              )}

                              <div className="grid grid-cols-2 gap-2 pt-2 font-body text-body-sm text-light-on-surface-variant">
                                <span>
                                  Available:{' '}
                                  <strong className="text-light-on-surface">
                                    {item.available_quantity} {item.quantity_unit}
                                  </strong>
                                </span>
                                <span>
                                  Reserved:{' '}
                                  <strong className="text-light-on-surface">
                                    {item.reserved_quantity} {item.quantity_unit}
                                  </strong>
                                </span>
                                <span className="col-span-2">
                                  Pickup: {formatDateTime(item.pickup_start)} –{' '}
                                  {formatDateTime(item.pickup_end)}
                                </span>
                                <span className="col-span-2">
                                  Expires: {formatDateTime(item.expiry_datetime)}
                                </span>
                              </div>
                            </div>
                          </div>

                          <footer className="px-gutter-md py-3 border-t border-light-outline-variant/40 bg-light-surface-container-lowest flex flex-wrap items-center gap-gutter-xs">
                            {item.status === 'draft' && (
                              <button
                                type="button"
                                onClick={() => handleApproveDraft(item)}
                                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-light-secondary text-light-on-secondary font-body text-label-sm hover:opacity-90"
                              >
                                <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
                                <span>Approve &amp; Publish</span>
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => setEditingListing(item)}
                              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-light-surface-container-low text-light-primary border border-light-outline-variant font-body text-label-sm hover:bg-light-surface-container"
                            >
                              <Edit3 className="w-3.5 h-3.5" aria-hidden="true" />
                              <span>Edit</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeleteListing(item)}
                              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-light-error-container text-light-on-error-container font-body text-label-sm hover:opacity-90 ml-auto"
                            >
                              <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                              <span>Delete</span>
                            </button>
                          </footer>
                        </article>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* 4. RESERVATIONS */}
            {activeSection === 'reservations' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                <div className="flex flex-wrap items-center justify-between gap-gutter-md">
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    Customer Reservations
                  </h2>
                  <select
                    value={reservationFilter}
                    onChange={(e) => setReservationFilter(e.target.value)}
                    className="px-3.5 py-1.5 rounded-full border border-light-outline-variant bg-light-surface-container-low font-body text-label-md"
                  >
                    <option value="all">All Statuses</option>
                    <option value="pending">Pending</option>
                    <option value="confirmed">Confirmed</option>
                    <option value="redeemed">Redeemed</option>
                    <option value="cancelled">Cancelled</option>
                  </select>
                </div>

                {reservations.length === 0 ? (
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    No reservations recorded yet for your listings.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                      <thead>
                        <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                          <th className="py-2.5 pr-4">ID</th>
                          <th className="py-2.5 pr-4">Food Item</th>
                          <th className="py-2.5 pr-4">Consumer</th>
                          <th className="py-2.5 pr-4">Qty / Total</th>
                          <th className="py-2.5 pr-4">Status</th>
                          <th className="py-2.5">Pickup Window</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                        {reservations.map((res) => (
                          <tr key={res.id}>
                            <td className="py-3 pr-4 font-mono">#{res.id}</td>
                            <td className="py-3 pr-4 font-semibold">{res.food_name}</td>
                            <td className="py-3 pr-4">
                              <p>{res.consumer_name}</p>
                              <p className="text-light-on-surface-variant">
                                {res.consumer_phone || res.consumer_email}
                              </p>
                            </td>
                            <td className="py-3 pr-4 font-mono">
                              {res.quantity} {res.quantity_unit} · ₹{Number(res.total_amount).toFixed(2)}
                            </td>
                            <td className="py-3 pr-4 capitalize font-semibold">
                              {res.reservation_status}
                            </td>
                            <td className="py-3 text-light-on-surface-variant">
                              {formatDateTime(res.pickup_start)} – {formatDateTime(res.pickup_end)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {/* 5. PICKUP VERIFICATION */}
            {activeSection === 'pickup' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                <div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    QR &amp; Pickup Code Verification
                  </h2>
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    Scan the consumer&apos;s QR ticket or manually enter its token. Only paid orders
                    for your store can be redeemed.
                  </p>
                  <Link
                    to="/producer/scan"
                    className="mt-3 inline-flex items-center gap-gutter-xs px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
                  >
                    <QrCode className="w-4 h-4" aria-hidden="true" />
                    Open Camera Scanner
                  </Link>
                </div>

                <form onSubmit={handleVerifyPickup} className="grid grid-cols-1 gap-gutter-md">
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="pickup-code" className="font-body text-label-md">
                      Pickup Token
                    </label>
                    <input
                      id="pickup-code"
                      type="text"
                      value={pickupInput.pickup_code}
                      onChange={(e) =>
                        setPickupInput({ ...pickupInput, pickup_code: e.target.value })
                      }
                      placeholder="Paste the token from the consumer's QR ticket"
                      className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
                    />
                  </div>
                  <div>
                    <button
                      type="submit"
                      className="inline-flex items-center gap-gutter-xs px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
                    >
                      <QrCode className="w-4 h-4" aria-hidden="true" />
                      <span>Verify &amp; Mark Redeemed</span>
                    </button>
                  </div>
                </form>

                {pickupResult && (
                  <div className="rounded-xl p-gutter-lg bg-light-secondary-container/40 border border-light-secondary/30 flex flex-col gap-1 font-body text-body-md">
                    <p className="font-headline text-title-lg text-light-primary">
                      Pickup Verified — Reservation #{pickupResult.reservation_id}
                    </p>
                    <p>
                      {pickupResult.quantity} {pickupResult.quantity_unit} of{' '}
                      <strong>{pickupResult.food_name}</strong> for {pickupResult.consumer_name}
                    </p>
                    <p className="font-mono text-body-sm text-light-secondary">
                      Amount: ₹{Number(pickupResult.total_amount).toFixed(2)} ·{' '}
                      {pickupResult.estimated_co2e_kg == null
                        ? 'CO₂e estimate unavailable (missing measured weight or food-type match).'
                        : `Estimated CO₂e avoided: ${Number(pickupResult.estimated_co2e_kg).toFixed(2)} kg`}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* 6. SALES ANALYTICS */}
            {activeSection === 'sales' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-lg">
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Sales Analytics
                </h2>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-gutter-md">
                  <div className="p-gutter-md rounded-lg bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">Total Revenue</p>
                    <p className="font-mono text-headline-md text-light-primary">
                      ₹{Number(analytics?.total_revenue ?? 0).toFixed(2)}
                    </p>
                  </div>
                  <div className="p-gutter-md rounded-lg bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">Redeemed Sales</p>
                    <p className="font-mono text-headline-md text-light-secondary">
                      ₹{Number(analytics?.redeemed_revenue ?? 0).toFixed(2)}
                    </p>
                  </div>
                  <div className="p-gutter-md rounded-lg bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">Total Orders</p>
                    <p className="font-mono text-headline-md text-light-on-surface">
                      {analytics?.total_orders ?? 0}
                    </p>
                  </div>
                  <div className="p-gutter-md rounded-lg bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">Avg Discount</p>
                    <p className="font-mono text-headline-md text-light-secondary">
                      {analytics?.average_discount_percent ?? 0}%
                    </p>
                  </div>
                </div>

                {analytics?.categories?.length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                      <thead>
                        <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                          <th className="py-2 pr-4">Category</th>
                          <th className="py-2 pr-4">Listings</th>
                          <th className="py-2 pr-4">Units Rescued</th>
                          <th className="py-2">Revenue</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                        {analytics.categories.map((cat) => (
                          <tr key={cat.category}>
                            <td className="py-2.5 pr-4 font-semibold">{cat.category_label}</td>
                            <td className="py-2.5 pr-4 font-mono">{cat.listings_count}</td>
                            <td className="py-2.5 pr-4 font-mono">{cat.units_rescued}</td>
                            <td className="py-2.5 font-mono">₹{Number(cat.revenue).toFixed(2)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {/* 7. ENVIRONMENTAL IMPACT */}
            {activeSection === 'impact' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-lg">
                <div>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    Environmental Impact
                  </h2>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {analytics?.estimation_basis}
                  </p>
                  <p className="font-body text-label-sm text-light-on-surface-variant">
                    {analytics?.data_mode} · Factor source: {analytics?.emission_factor_source} ·{' '}
                    {analytics?.emission_factor_version} ·{' '}
                    <a
                      href="https://ourworldindata.org/grapher/ghg-per-kg-poore"
                      target="_blank"
                      rel="noreferrer"
                      className="text-light-primary underline"
                    >
                      View dataset
                    </a>
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-4 gap-gutter-md">
                  <div className="p-gutter-lg rounded-xl bg-light-primary text-light-on-primary">
                    <p className="font-body text-label-md text-light-on-primary-container">
                      Estimated CO₂e Avoided
                    </p>
                    <p className="font-mono text-headline-lg mt-1">
                      {Number(analytics?.total_co2e_avoided_kg ?? 0).toFixed(2)} kg
                    </p>
                  </div>
                  <div className="p-gutter-lg rounded-xl bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">
                      Food Weight Rescued (estimated)
                    </p>
                    <p className="font-mono text-headline-lg text-light-secondary mt-1">
                      {Number(analytics?.estimated_food_weight_kg ?? 0).toFixed(2)} kg
                    </p>
                  </div>
                  <div className="p-gutter-lg rounded-xl bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">
                      Completed Pickups
                    </p>
                    <p className="font-mono text-headline-lg text-light-primary mt-1">
                      {analytics?.redeemed_orders ?? 0}
                    </p>
                  </div>
                  <div className="p-gutter-lg rounded-xl bg-light-surface-container-low">
                    <p className="font-body text-label-md text-light-on-surface-variant">
                      Pickups without an estimate
                    </p>
                    <p className="font-mono text-headline-lg text-light-primary mt-1">
                      {analytics?.impact_unavailable_count ?? 0}
                    </p>
                  </div>
                </div>

                <section className="flex flex-col gap-gutter-md">
                  <h3 className="font-headline text-title-lg text-light-on-surface">
                    Monthly Impact
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                      <thead>
                        <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                          <th className="py-2.5 pr-4">Month</th>
                          <th className="py-2.5 pr-4">Completed pickups</th>
                          <th className="py-2.5 pr-4">Rescued food (estimated weight)</th>
                          <th className="py-2.5">Estimated CO₂e avoided</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                        {(analytics?.monthly_impact || []).map((month) => (
                          <tr key={month.month}>
                            <td className="py-3 pr-4">{month.month}</td>
                            <td className="py-3 pr-4">{month.completed_pickups}</td>
                            <td className="py-3 pr-4">
                              {Number(month.food_rescued_kg).toFixed(2)} kg
                            </td>
                            <td className="py-3">
                              {Number(month.estimated_co2e_kg).toFixed(2)} kg CO₂e
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              </div>
            )}

            {/* 8. BUSINESS PROFILE */}
            {activeSection === 'profile' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Business Profile
                </h2>

                <form onSubmit={handleSaveBusinessProfile} className="flex flex-col gap-gutter-md">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                    <div className="flex flex-col gap-gutter-xs">
                      <label htmlFor="biz-contact" className="font-body text-label-md">
                        Contact Name
                      </label>
                      <input
                        id="biz-contact"
                        type="text"
                        value={bizForm.name}
                        onChange={(e) => setBizForm({ ...bizForm, name: e.target.value })}
                        className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                      />
                    </div>
                    <div className="flex flex-col gap-gutter-xs">
                      <label htmlFor="biz-phone" className="font-body text-label-md">
                        Phone
                      </label>
                      <input
                        id="biz-phone"
                        type="tel"
                        value={bizForm.phone}
                        onChange={(e) => setBizForm({ ...bizForm, phone: e.target.value })}
                        className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                      />
                    </div>
                    <div className="flex flex-col gap-gutter-xs">
                      <label htmlFor="biz-name" className="font-body text-label-md">
                        Business Name
                      </label>
                      <input
                        id="biz-name"
                        type="text"
                        value={bizForm.business_name}
                        onChange={(e) => setBizForm({ ...bizForm, business_name: e.target.value })}
                        className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                      />
                    </div>
                    <div className="flex flex-col gap-gutter-xs">
                      <label htmlFor="biz-type" className="font-body text-label-md">
                        Business Type
                      </label>
                      <select
                        id="biz-type"
                        value={bizForm.business_type}
                        onChange={(e) => setBizForm({ ...bizForm, business_type: e.target.value })}
                        className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                      >
                        {BUSINESS_TYPES.map((bt) => (
                          <option key={bt.value} value={bt.value}>
                            {bt.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="biz-address" className="font-body text-label-md">
                      Business Address
                    </label>
                    <textarea
                      id="biz-address"
                      rows={2}
                      value={bizForm.address}
                      onChange={(e) => setBizForm({ ...bizForm, address: e.target.value })}
                      className="px-3.5 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                    />
                  </div>
                  <div>
                    <button
                      type="submit"
                      className="px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
                    >
                      Save Business Profile
                    </button>
                  </div>
                </form>
              </div>
            )}

            {/* 9. NOTIFICATIONS */}
            {activeSection === 'notifications' && (
              <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
                <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    Reservation &amp; Store Notifications
                  </h2>
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={handleMarkAllRead}
                      className="px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md"
                    >
                      Mark All Read
                    </button>
                  )}
                </div>

                {notifications.length === 0 ? (
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    No notifications yet. New customer reservations and pickup confirmations appear
                    here automatically.
                  </p>
                ) : (
                  <ul className="flex flex-col gap-gutter-sm">
                    {notifications.map((notif) => (
                      <li
                        key={notif.id}
                        className={`p-gutter-md rounded-lg border flex flex-wrap items-center justify-between gap-gutter-sm ${
                          notif.read_status
                            ? 'bg-light-surface-container-low border-light-outline-variant/40'
                            : 'bg-light-secondary-container/30 border-light-secondary/40'
                        }`}
                      >
                        <div>
                          <p className="font-body text-body-md text-light-on-surface">
                            {notif.message}
                          </p>
                          <p className="font-body text-body-sm text-light-on-surface-variant">
                            {formatDateTime(notif.created_at)}
                          </p>
                        </div>
                        {!notif.read_status && (
                          <button
                            type="button"
                            onClick={() => handleMarkNotificationRead(notif.id)}
                            className="px-3 py-1 rounded-full bg-light-primary text-light-on-primary font-body text-label-sm"
                          >
                            Mark Read
                          </button>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>
        </div>
      </main>

      <Footer />
    </div>
  );
}
