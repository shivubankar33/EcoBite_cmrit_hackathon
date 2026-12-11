import { Link } from 'react-router-dom';
import { Clock, Heart, Leaf, MapPin } from 'lucide-react';
import { getFoodImageUrl, handleFoodImageError } from '../../utils/foodImage';

function formatWindow(startIso, endIso) {
  const start = new Date(startIso);
  const end = new Date(endIso);
  const fmt = (d) => d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  return `${fmt(start)}–${fmt(end)}`;
}

export default function FoodListingCard({ item, onToggleFavourite }) {
  const producer = item.producer;

  return (
    <article className="bg-light-surface-container-lowest rounded-xl overflow-hidden shadow-[0_4px_20px_-4px_rgba(1,45,29,0.08)] border border-light-outline-variant/40 flex flex-col justify-between">
      <div>
        <div className="relative h-48 bg-light-surface-container-low">
          <img
            src={getFoodImageUrl(item.image_url, item.category)}
            onError={(e) => handleFoodImageError(e, item.category)}
            alt={item.food_name}
            className="w-full h-full object-cover"
          />

          <span className="absolute top-3 left-3 inline-flex items-center px-2.5 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
            -{item.discount_percent}% Off
          </span>

          {item.distance_km !== null && item.distance_km !== undefined && (
            <span className="absolute top-3 right-12 inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-light-surface-container-lowest/95 text-light-on-surface font-mono text-mono-sm tabular-nums">
              <MapPin className="w-3 h-3 text-light-secondary" aria-hidden="true" />
              {item.distance_km} km
            </span>
          )}

          {onToggleFavourite && (
            <button
              type="button"
              onClick={() => onToggleFavourite(producer.id)}
              aria-label={
                producer.is_favourited
                  ? `Remove ${producer.business_name} from favourites`
                  : `Add ${producer.business_name} to favourites`
              }
              className="absolute top-2.5 right-2.5 w-8 h-8 rounded-full bg-light-surface-container-lowest/95 flex items-center justify-center shadow-sm hover:scale-105 transition-transform"
            >
              <Heart
                className={`w-4 h-4 ${
                  producer.is_favourited
                    ? 'fill-light-error text-light-error'
                    : 'text-light-on-surface-variant'
                }`}
              />
            </button>
          )}
        </div>

        <div className="p-gutter-lg flex flex-col gap-gutter-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="font-body text-label-sm text-light-secondary">
              {item.category_label}
            </span>
            {item.pickup_available_now && (
              <span className="px-2 py-0.5 rounded-full bg-light-secondary-container/50 text-light-on-secondary-container font-body text-label-sm">
                Pickup Now
              </span>
            )}
          </div>

          <Link
            to={`/consumer/food/${item.id}`}
            className="font-headline text-title-lg text-light-on-surface hover:text-light-primary transition-colors"
          >
            {item.food_name}
          </Link>

          <p className="font-body text-body-sm text-light-on-surface-variant">
            {producer.business_name} · {item.available_quantity} {item.quantity_unit} left
          </p>

          {item.description && (
            <p className="font-body text-body-sm text-light-on-surface-variant line-clamp-2 pt-0.5">
              {item.description}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-gutter-md pt-2 text-light-on-surface-variant font-body text-body-sm">
            <span className="inline-flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" aria-hidden="true" />
              {formatWindow(item.pickup_start, item.pickup_end)}
            </span>
            <span className="inline-flex items-center gap-1 text-light-secondary">
              <Leaf className="w-3.5 h-3.5" aria-hidden="true" />
              {item.estimated_co2e_per_unit_kg == null
                ? 'CO₂e estimate unavailable'
                : `Potential ~${Number(item.estimated_co2e_per_unit_kg).toFixed(2)} kg CO₂e / unit`}
            </span>
          </div>
        </div>
      </div>

      <footer className="px-gutter-lg py-gutter-md border-t border-light-outline-variant/40 flex items-center justify-between gap-gutter-sm">
        <div className="flex items-baseline gap-2">
          <span className="font-mono text-title-lg text-light-primary tabular-nums">
            ₹{Number(item.discounted_price).toFixed(0)}
          </span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant line-through tabular-nums">
            ₹{Number(item.original_price).toFixed(0)}
          </span>
        </div>

        <Link
          to={`/consumer/food/${item.id}`}
          className="inline-flex items-center justify-center px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container transition-colors duration-state-change"
        >
          {item.existing_active_reservation_id ? 'View Order' : 'View & Reserve'}
        </Link>
      </footer>
    </article>
  );
}
