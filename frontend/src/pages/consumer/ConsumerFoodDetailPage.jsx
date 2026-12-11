import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  CalendarClock,
  CheckCircle2,
  Flag,
  Heart,
  Leaf,
  MapPin,
  QrCode,
  Store,
} from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import { getFoodImageUrl, handleFoodImageError } from '../../utils/foodImage';
import {
  createConsumerReservation,
  fetchConsumerListingDetail,
  reportConsumerListing,
  toggleConsumerFavourite,
} from '../../services/consumerService';

function formatFullDateTime(iso) {
  return new Date(iso).toLocaleString([], {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function ConsumerFoodDetailPage() {
  const { listingId } = useParams();
  const [item, setItem] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [loading, setLoading] = useState(true);
  const [reserving, setReserving] = useState(false);
  const [error, setError] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('upi_demo');
  const [paymentResult, setPaymentResult] = useState(null);
  const [reportReason, setReportReason] = useState('');
  const [reporting, setReporting] = useState(false);
  const [reportNotice, setReportNotice] = useState('');

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchConsumerListingDetail(listingId);
      setItem(data);
      setQuantity(1);
    } catch (err) {
      setError(err.message || 'Unable to load food listing details.');
    } finally {
      setLoading(false);
    }
  }, [listingId]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  const handleToggleFav = async () => {
    if (!item) return;
    try {
      await toggleConsumerFavourite(item.producer.id);
      await loadDetail();
    } catch (err) {
      setError(err.message || 'Failed to update favourites.');
    }
  };

  const handleReportListing = async (event) => {
    event.preventDefault();
    if (!item) return;
    setReporting(true);
    setError('');
    setReportNotice('');
    try {
      await reportConsumerListing(item.id, reportReason.trim());
      setReportReason('');
      setReportNotice('Thank you. Your report has been sent to EcoBite administrators.');
    } catch (err) {
      setError(err.message || 'Unable to submit listing report.');
    } finally {
      setReporting(false);
    }
  };

  const handleReserve = async (e) => {
    e.preventDefault();
    if (!item) return;

    const maxAvailable = Number(item.available_quantity);
    if (quantity <= 0 || quantity > maxAvailable) {
      setError(`Please select a quantity between 1 and ${maxAvailable}.`);
      return;
    }

    setError('');
    setReserving(true);
    try {
      const order = await createConsumerReservation({
        listing_id: item.id,
        quantity: Number(quantity).toFixed(2),
        payment_method: paymentMethod,
      });
      setPaymentResult(order);
      await loadDetail();
    } catch (err) {
      setError(err.message || 'Could not complete reservation.');
    } finally {
      setReserving(false);
    }
  };

  if (loading) {
    return (
      <ConsumerLayout title="Food Details">
        <p className="font-body text-body-md text-light-on-surface-variant">
          Loading food deal details…
        </p>
      </ConsumerLayout>
    );
  }

  if (!item) {
    return (
      <ConsumerLayout title="Food Details">
        <div className="rounded-xl p-gutter-xl bg-light-surface-container-lowest border border-light-outline-variant/40 flex flex-col gap-gutter-md items-start">
          <p className="font-body text-body-md text-light-error">{error || 'Listing not found.'}</p>
          <Link
            to="/explore"
            className="inline-flex items-center gap-1 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Back to Explore</span>
          </Link>
        </div>
      </ConsumerLayout>
    );
  }

  const maxQty = Math.max(1, Math.floor(Number(item.available_quantity)));
  const totalPrice = (Number(item.discounted_price) * Number(quantity)).toFixed(2);
  const totalCo2e = (Number(item.estimated_co2e_per_unit_kg) * Number(quantity)).toFixed(2);

  return (
    <ConsumerLayout
      actions={
        <Link
          to="/explore"
          className="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-md text-light-primary"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          <span>Back to Explore</span>
        </Link>
      }
    >
      {error && (
        <div
          role="alert"
          className="flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-start">
        {/* Left: Photo + Full Food & Producer Details */}
        <section className="lg:col-span-7 bg-light-surface-container-lowest rounded-xl overflow-hidden border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]">
          <div className="relative h-72 sm:h-80 bg-light-surface-container-low">
            <img
              src={getFoodImageUrl(item.image_url, item.category)}
              onError={(e) => handleFoodImageError(e, item.category)}
              alt={item.food_name}
              className="w-full h-full object-cover"
            />
            <span className="absolute top-4 left-4 px-3 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-lg">
              -{item.discount_percent}% Off
            </span>
          </div>

          <div className="p-gutter-xl flex flex-col gap-gutter-md">
            <div className="flex flex-wrap items-start justify-between gap-gutter-sm">
              <div>
                <span className="font-body text-label-md text-light-secondary">
                  {item.category_label}
                </span>
                <h1 className="font-headline text-headline-lg text-light-on-surface">
                  {item.food_name}
                </h1>
              </div>

              <button
                type="button"
                onClick={handleToggleFav}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-light-surface-container-low border border-light-outline-variant font-body text-label-md hover:border-light-primary"
              >
                <Heart
                  className={`w-4 h-4 ${
                    item.producer.is_favourited
                      ? 'fill-light-error text-light-error'
                      : 'text-light-on-surface-variant'
                  }`}
                />
                <span>{item.producer.is_favourited ? 'Favourited' : 'Save Store'}</span>
              </button>
            </div>

            {item.description && (
              <p className="font-body text-body-lg text-light-on-surface-variant">
                {item.description}
              </p>
            )}

            {/* Producer, Schedule, Location & Impact Metadata */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md pt-gutter-sm border-t border-light-outline-variant/40">
              <div className="flex items-start gap-gutter-sm">
                <Store className="w-5 h-5 text-light-primary shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <p className="font-body text-label-md text-light-on-surface">
                    {item.producer.business_name}
                  </p>
                  <p className="font-body text-body-sm text-light-on-surface-variant capitalize">
                    {item.producer.business_type} · {item.producer.verification_status}
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-gutter-sm">
                <MapPin className="w-5 h-5 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <p className="font-body text-label-md text-light-on-surface">Pickup Location</p>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {item.producer.address}
                    {item.distance_km !== null ? ` (${item.distance_km} km away)` : ''}
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-gutter-sm">
                <CalendarClock className="w-5 h-5 text-light-primary shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <p className="font-body text-label-md text-light-on-surface">Pickup Window</p>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {formatFullDateTime(item.pickup_start)} – {formatFullDateTime(item.pickup_end)}
                  </p>
                  <p className="font-body text-body-sm text-warning mt-0.5">
                    Expires: {formatFullDateTime(item.expiry_datetime)}
                  </p>
                </div>
              </div>

              <div className="flex items-start gap-gutter-sm">
                <Leaf className="w-5 h-5 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <p className="font-body text-label-md text-light-on-surface">
                    Environmental Impact Estimate
                  </p>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {item.estimated_co2e_per_unit_kg == null
                      ? 'An estimate requires a documented food-type match and measured food weight.'
                      : `~${Number(item.estimated_co2e_per_unit_kg).toFixed(4)} kg CO₂e per ${item.quantity_unit}, using the ${item.carbon_factor_label} factor. This is an estimate, not a direct measurement.`}
                  </p>
                </div>
              </div>
            </div>

            <form
              onSubmit={handleReportListing}
              className="pt-gutter-md border-t border-light-outline-variant/40 flex flex-col gap-gutter-sm"
            >
              <label htmlFor="listing-report-reason" className="font-body text-label-md text-light-on-surface">
                Report a listing concern
              </label>
              <textarea
                id="listing-report-reason"
                required
                minLength={10}
                maxLength={1000}
                rows={3}
                value={reportReason}
                onChange={(event) => setReportReason(event.target.value)}
                placeholder="Describe an inaccurate or inappropriate listing (10–1000 characters)."
                className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
              />
              {reportNotice && <p role="status" className="font-body text-body-sm text-light-secondary">{reportNotice}</p>}
              <button
                type="submit"
                disabled={reporting}
                className="inline-flex items-center gap-1.5 self-start px-3.5 py-2 rounded-full bg-light-surface-container-low border border-light-outline-variant font-body text-label-sm disabled:opacity-60"
              >
                <Flag className="w-4 h-4" aria-hidden="true" />
                {reporting ? 'Sending report…' : 'Report listing'}
              </button>
            </form>
          </div>
        </section>

        {/* Right: Atomic Reservation Checkout Card */}
        <aside className="lg:col-span-5 bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
          <div className="flex items-baseline justify-between border-b border-light-outline-variant/40 pb-gutter-md">
            <div>
              <p className="font-body text-label-md text-light-on-surface-variant">Deal Price</p>
              <div className="flex items-baseline gap-2 mt-1">
                <span className="font-mono text-headline-lg text-light-primary">
                  ₹{Number(item.discounted_price).toFixed(2)}
                </span>
                <span className="font-mono text-body-md text-light-on-surface-variant line-through">
                  ₹{Number(item.original_price).toFixed(2)}
                </span>
              </div>
            </div>
            <div className="text-right">
              <p className="font-body text-label-md text-light-on-surface-variant">Available</p>
              <p className="font-mono text-title-lg text-light-secondary mt-1">
                {item.available_quantity} {item.quantity_unit}
              </p>
            </div>
          </div>

          {paymentResult ? (
            <section
              role={paymentResult.payment_status === 'captured' ? 'status' : 'alert'}
              className={`rounded-xl p-gutter-lg border flex flex-col gap-gutter-sm ${
                paymentResult.payment_status === 'captured'
                  ? 'bg-light-secondary-container/50 text-light-on-secondary-container border-light-secondary/40'
                  : 'bg-light-error-container text-light-on-error-container border-light-error/30'
              }`}
            >
              <div className="flex items-center gap-2">
                {paymentResult.payment_status === 'captured' ? (
                  <CheckCircle2 className="w-5 h-5" aria-hidden="true" />
                ) : (
                  <AlertCircle className="w-5 h-5" aria-hidden="true" />
                )}
                <h2 className="font-headline text-title-lg">
                  {paymentResult.payment_status === 'captured' ? 'Payment successful' : 'Payment failed'}
                </h2>
              </div>
              <p className="font-body text-label-md">DEMO / SIMULATED TRANSACTION</p>
              <p className="font-body text-body-sm">
                Transaction ID: <span className="font-mono break-all">{paymentResult.transaction_id}</span>
              </p>
              {paymentResult.payment_status === 'captured' ? (
                <>
                  <p className="font-body text-body-sm">
                    Reservation #{paymentResult.id} confirmed · ₹{Number(paymentResult.total_amount).toFixed(2)}
                  </p>
                  <Link
                    to={`/consumer/tickets/${paymentResult.id}`}
                    className="inline-flex items-center justify-center gap-1.5 px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
                  >
                    <QrCode className="w-4 h-4" aria-hidden="true" />
                    <span>Open QR Pickup Ticket</span>
                  </Link>
                </>
              ) : (
                <>
                  <p className="font-body text-body-sm">
                    No real payment was made. The reservation was cancelled and its quantity released.
                  </p>
                  <button
                    type="button"
                    onClick={() => setPaymentResult(null)}
                    className="px-gutter-lg py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-md"
                  >
                    Try Demo Payment Again
                  </button>
                </>
              )}
            </section>
          ) : item.existing_active_reservation_id ? (
            <div className="rounded-lg p-gutter-md bg-light-surface-container-low border border-light-outline-variant/50 flex flex-col gap-gutter-sm">
              <p className="font-body text-body-md text-light-on-surface">
                You already have an active reservation (Order #{item.existing_active_reservation_id})
                for this listing.
              </p>
              <div className="flex flex-wrap gap-2">
                <Link
                  to={`/consumer/tickets/${item.existing_active_reservation_id}`}
                  className="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
                >
                  <QrCode className="w-4 h-4" aria-hidden="true" />
                  <span>View QR Ticket</span>
                </Link>
                <Link
                  to="/consumer/orders"
                  className="inline-flex items-center px-gutter-md py-2 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-md"
                >
                  My Orders
                </Link>
              </div>
            </div>
          ) : !item.is_available ? (
            <div className="rounded-lg p-gutter-md bg-light-error-container text-light-on-error-container font-body text-body-md">
              This listing is currently {item.status.replace('_', ' ')} and cannot be reserved.
            </div>
          ) : (
            <form onSubmit={handleReserve} className="flex flex-col gap-gutter-md">
              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="reserve-qty" className="font-body text-label-md text-light-on-surface">
                  Select Quantity ({item.quantity_unit})
                </label>
                <input
                  id="reserve-qty"
                  type="number"
                  min="1"
                  max={maxQty}
                  step="1"
                  value={quantity}
                  onChange={(e) => setQuantity(Math.max(1, Number(e.target.value) || 1))}
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-body-md"
                />
              </div>

              <fieldset className="flex flex-col gap-gutter-xs">
                <legend className="font-body text-label-md text-light-on-surface">
                  Payment method
                </legend>
                <label className="flex items-center gap-2 rounded-lg border border-light-outline-variant/60 p-3 font-body text-body-sm">
                  <input
                    type="radio"
                    name="payment-method"
                    value="upi_demo"
                    checked={paymentMethod === 'upi_demo'}
                    onChange={() => setPaymentMethod('upi_demo')}
                  />
                  UPI (Demo)
                </label>
                <label className="flex items-center gap-2 rounded-lg border border-light-outline-variant/60 p-3 font-body text-body-sm">
                  <input
                    type="radio"
                    name="payment-method"
                    value="card_demo"
                    checked={paymentMethod === 'card_demo'}
                    onChange={() => setPaymentMethod('card_demo')}
                  />
                  Credit/Debit Card (Demo)
                </label>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Simulated only. Do not enter a UPI PIN, card number, CVV, or banking details.
                </p>
              </fieldset>

              <div className="rounded-lg p-gutter-md bg-light-surface-container-low flex flex-col gap-2 font-body text-body-sm">
                <div className="flex justify-between">
                  <span className="text-light-on-surface-variant">Total Price</span>
                  <span className="font-mono text-title-md text-light-primary">₹{totalPrice}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-light-on-surface-variant">Estimated CO₂e Saved</span>
                  <span className="font-mono text-light-secondary">{totalCo2e} kg CO₂e</span>
                </div>
              </div>

              <button
                type="submit"
                disabled={reserving}
                className="w-full py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors"
              >
                {reserving ? 'Processing demo payment…' : `Pay ₹${totalPrice} · Demo`}
              </button>
            </form>
          )}
        </aside>
      </div>
    </ConsumerLayout>
  );
}
