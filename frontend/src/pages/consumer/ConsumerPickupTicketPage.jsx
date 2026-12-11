import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Check, Copy, MapPin, QrCode } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import QrCodeSvg from '../../components/consumer/QrCodeSvg';
import { fetchConsumerOrders, fetchConsumerTicket } from '../../services/consumerService';

function formatDateTime(iso) {
  return new Date(iso).toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function ConsumerPickupTicketPage() {
  const { reservationId } = useParams();
  const [ticket, setTicket] = useState(null);
  const [orders, setOrders] = useState([]);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');

    if (reservationId) {
      fetchConsumerTicket(reservationId)
        .then((data) => {
          if (active) setTicket(data);
        })
        .catch((err) => {
          if (active) setError(err.message || 'Unable to load pickup ticket.');
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    } else {
      fetchConsumerOrders('all')
        .then((list) => {
          if (active) {
            setOrders(
              list.filter(
                (o) => o.reservation_status === 'confirmed' || o.reservation_status === 'redeemed'
              )
            );
          }
        })
        .catch((err) => {
          if (active) setError(err.message || 'Unable to load pickup tickets.');
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }

    return () => {
      active = false;
    };
  }, [reservationId]);

  const handleCopyCode = async () => {
    if (!ticket?.pickup_code) return;
    try {
      await navigator.clipboard.writeText(ticket.pickup_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <ConsumerLayout
      title="QR Pickup Ticket"
      subtitle="Present this scannable QR code or pickup code to the store staff when collecting your surplus food."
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
          Loading pickup ticket…
        </p>
      ) : reservationId && ticket ? (
        <div className="max-w-xl mx-auto w-full bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_8px_28px_-6px_rgba(1,45,29,0.12)] flex flex-col items-center text-center gap-gutter-md">
          <div className="flex flex-wrap items-center justify-center gap-2">
            <span className="px-3 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md capitalize">
              Ticket: {ticket.ticket_status}
            </span>
            <span className="px-3 py-1 rounded-full bg-light-surface-container-low text-light-on-surface font-body text-label-md capitalize">
              Reservation: {ticket.reservation_status}
            </span>
            <span className="font-mono text-mono-sm text-light-on-surface-variant">
              Reservation #{ticket.reservation_id}
            </span>
          </div>

          <h2 className="font-headline text-headline-md text-light-on-surface">
            {ticket.food_name}
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant">
            {ticket.category} · {ticket.quantity} {ticket.quantity_unit} · Total ₹
            {Number(ticket.total_amount).toFixed(2)}
          </p>

          {ticket.pickup_code ? (
            <QrCodeSvg value={ticket.qr_payload || ticket.pickup_code} size={200} />
          ) : (
            <p className="rounded-lg px-gutter-md py-3 bg-light-surface-container-low font-body text-body-sm text-light-on-surface-variant">
              This ticket has already been redeemed. Its QR token cannot be reused.
            </p>
          )}

          {ticket.pickup_code && (
            <div className="flex items-center gap-2 px-gutter-md py-2 rounded-full bg-light-surface-container-low border border-light-outline-variant/60">
              <span className="font-mono text-title-md text-light-primary select-all break-all">
                {ticket.pickup_code}
              </span>
              <button
                type="button"
                onClick={handleCopyCode}
                aria-label="Copy pickup token"
                className="text-light-secondary hover:opacity-80"
              >
                {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              </button>
            </div>
          )}

          <div className="w-full pt-gutter-md border-t border-light-outline-variant/40 text-left flex flex-col gap-1.5 font-body text-body-sm text-light-on-surface-variant">
            <p className="inline-flex items-start gap-1.5 text-light-on-surface font-semibold">
              <MapPin className="w-4 h-4 shrink-0 mt-0.5 text-light-secondary" aria-hidden="true" />
              <span>
                {ticket.business_name} — {ticket.business_address}
              </span>
            </p>
            <p>
              Pickup Window: {formatDateTime(ticket.pickup_start)} – {formatDateTime(ticket.pickup_end)}
            </p>
            <p>Ticket Expires: {formatDateTime(ticket.expires_at)}</p>
            {ticket.redeemed_at && (
              <p className="text-light-secondary font-semibold">
                Redeemed at: {formatDateTime(ticket.redeemed_at)}
              </p>
            )}
          </div>

          <Link
            to="/consumer/orders"
            className="px-gutter-lg py-2 rounded-full bg-light-surface-container-low text-light-primary border border-light-outline-variant font-body text-label-md"
          >
            Back to My Orders
          </Link>
        </div>
      ) : orders.length === 0 ? (
        <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 text-center flex flex-col items-center gap-gutter-sm">
          <p className="font-headline text-title-lg text-light-on-surface">
            No QR pickup tickets yet
          </p>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Reserve a surplus food deal to generate your pickup QR ticket.
          </p>
          <Link
            to="/explore"
            className="px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-md"
          >
            Explore Deals
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
          {orders.map((order) => (
            <Link
              key={order.id}
              to={`/consumer/tickets/${order.id}`}
              className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 hover:border-light-secondary flex items-center justify-between gap-gutter-md"
            >
              <div>
                <p className="font-mono text-mono-sm text-light-secondary">
                  {order.pickup_code || `Order #${order.id}`}
                </p>
                <h2 className="font-headline text-title-lg text-light-on-surface">
                  {order.food_name}
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {order.business_name} · {order.reservation_status}
                </p>
              </div>
              <QrCode className="w-8 h-8 text-light-primary shrink-0" aria-hidden="true" />
            </Link>
          ))}
        </div>
      )}
    </ConsumerLayout>
  );
}
