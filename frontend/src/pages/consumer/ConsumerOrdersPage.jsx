import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { QrCode, XCircle } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import { getFoodImageUrl, handleFoodImageError } from '../../utils/foodImage';
import {
  cancelConsumerReservation,
  fetchConsumerOrders,
} from '../../services/consumerService';

const ORDER_FILTERS = [
  { id: 'all', label: 'All Orders' },
  { id: 'active', label: 'Active' },
  { id: 'redeemed', label: 'Redeemed' },
  { id: 'cancelled', label: 'Cancelled' },
];

const STATUS_BADGE = {
  confirmed: 'bg-light-secondary-container text-light-on-secondary-container',
  pending: 'bg-light-surface-container-high text-light-on-surface',
  redeemed: 'bg-light-primary text-light-on-primary',
  cancelled: 'bg-light-error-container text-light-on-error-container',
  expired: 'bg-light-error-container text-light-on-error-container',
};

function formatDateTime(iso) {
  return new Date(iso).toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function ConsumerOrdersPage({ mode = 'orders' }) {
  const [statusFilter, setStatusFilter] = useState(mode === 'reservations' ? 'active' : 'all');
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: '', message: '' });

  useEffect(() => {
    setStatusFilter(mode === 'reservations' ? 'active' : 'all');
  }, [mode]);

  const loadOrders = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchConsumerOrders(statusFilter);
      setOrders(data);
    } catch (err) {
      setBanner({
        type: 'error',
        message: err.message || 'Unable to load your reservations.',
      });
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  const handleCancel = async (orderId) => {
    setBanner({ type: '', message: '' });
    try {
      await cancelConsumerReservation(orderId);
      setBanner({
        type: 'success',
        message: `Reservation #${orderId} cancelled and inventory restored.`,
      });
      await loadOrders();
    } catch (err) {
      setBanner({
        type: 'error',
        message: err.message || 'Could not cancel reservation.',
      });
    }
  };

  return (
    <ConsumerLayout
      title={mode === 'reservations' ? 'Active Reservations' : 'My Orders'}
      subtitle="Track your reserved food boxes, view QR pickup tickets, or cancel before pickup."
      actions={
        <div className="flex flex-wrap gap-1.5">
          {ORDER_FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setStatusFilter(f.id)}
              className={`px-3.5 py-1.5 rounded-full font-body text-label-md transition-colors ${
                statusFilter === f.id
                  ? 'bg-light-primary text-light-on-primary'
                  : 'bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant/60'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      }
    >
      {banner.message && (
        <div
          role={banner.type === 'error' ? 'alert' : 'status'}
          className={`rounded-lg px-gutter-md py-3 font-body text-body-sm border ${
            banner.type === 'error'
              ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
              : 'bg-light-secondary-container/50 text-light-on-secondary-container border-light-secondary/30'
          }`}
        >
          {banner.message}
        </div>
      )}

      {loading ? (
        <p className="font-body text-body-md text-light-on-surface-variant">Loading orders…</p>
      ) : orders.length === 0 ? (
        <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 text-center flex flex-col items-center gap-gutter-sm">
          <p className="font-headline text-title-lg text-light-on-surface">
            No orders in this view
          </p>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Browse surplus food near you to reserve your next meal box.
          </p>
          <Link
            to="/explore"
            className="px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
          >
            Explore Deals
          </Link>
        </div>
      ) : (
        <div className="flex flex-col gap-gutter-md">
          {orders.map((order) => (
            <article
              key={order.id}
              className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-wrap items-center justify-between gap-gutter-md"
            >
              <div className="flex items-start gap-gutter-md">
                <div className="w-20 h-20 rounded-lg overflow-hidden bg-light-surface-container-low shrink-0">
                  <img
                    src={getFoodImageUrl(order.image_url, order.category)}
                    onError={(e) => handleFoodImageError(e, order.category)}
                    alt={order.food_name}
                    className="w-full h-full object-cover"
                  />
                </div>

                <div className="flex flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-mono-sm text-light-on-surface-variant">
                      Order #{order.id}
                    </span>
                    <span
                      className={`px-2.5 py-0.5 rounded-full font-body text-label-sm capitalize ${
                        STATUS_BADGE[order.reservation_status] || STATUS_BADGE.pending
                      }`}
                    >
                      {order.reservation_status}
                    </span>
                  </div>

                  <Link
                    to={`/consumer/food/${order.listing_id}`}
                    className="font-headline text-title-lg text-light-on-surface hover:text-light-primary"
                  >
                    {order.food_name}
                  </Link>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {order.business_name} · {order.business_address}
                  </p>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    Qty: <strong>{order.quantity} {order.quantity_unit}</strong> · Total:{' '}
                    <strong className="font-mono text-light-primary">
                      ₹{Number(order.total_amount).toFixed(2)}
                    </strong>{' '}
                    · Pickup: {formatDateTime(order.pickup_start)} – {formatDateTime(order.pickup_end)}
                  </p>
                  {order.is_demo && order.transaction_id && (
                    <p className="font-body text-body-sm text-light-on-surface-variant">
                      DEMO / SIMULATED · {order.payment_method === 'upi_demo' ? 'UPI' : 'Card'} ·{' '}
                      {order.payment_status} · Transaction:{' '}
                      <span className="font-mono break-all">{order.transaction_id}</span>
                    </p>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {(order.reservation_status === 'confirmed' ||
                  order.reservation_status === 'redeemed') && (
                  <Link
                    to={`/consumer/tickets/${order.id}`}
                    className="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
                  >
                    <QrCode className="w-4 h-4" aria-hidden="true" />
                    <span>QR Pickup Ticket</span>
                  </Link>
                )}
                {(order.reservation_status === 'confirmed' ||
                  order.reservation_status === 'pending') && (
                  <button
                    type="button"
                    onClick={() => handleCancel(order.id)}
                    className="inline-flex items-center gap-1 px-gutter-md py-2 rounded-full bg-light-error-container text-light-on-error-container font-body text-label-md hover:opacity-90"
                  >
                    <XCircle className="w-4 h-4" aria-hidden="true" />
                    <span>Cancel</span>
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </ConsumerLayout>
  );
}
