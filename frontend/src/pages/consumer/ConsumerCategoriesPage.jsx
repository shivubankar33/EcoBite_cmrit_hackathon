import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Tag } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import { fetchConsumerCategories } from '../../services/consumerService';

export default function ConsumerCategoriesPage() {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    fetchConsumerCategories()
      .then((data) => {
        if (active) setCategories(data);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load food categories.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <ConsumerLayout
      title="Food Categories"
      subtitle="Browse live surplus food availability across every EcoBite food category."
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
          Loading categories…
        </p>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-gutter-lg">
          {categories.map((cat) => (
            <Link
              key={cat.category}
              to={`/explore?category=${cat.category}`}
              className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] hover:border-light-secondary transition-colors flex flex-col justify-between gap-gutter-md"
            >
              <div className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
                    <Tag className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>{cat.active_listings_count} available</span>
                  </span>
                  {cat.max_discount_percent > 0 && (
                    <span className="font-mono text-label-md text-light-secondary">
                      Up to -{cat.max_discount_percent}%
                    </span>
                  )}
                </div>

                <h2 className="font-headline text-headline-md text-light-on-surface mt-2">
                  {cat.label}
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {cat.min_discounted_price !== null
                    ? `Starting from ₹${Number(cat.min_discounted_price).toFixed(0)}`
                    : 'No active deals in this category right now'}
                </p>
              </div>

              <span className="inline-flex items-center gap-1 font-body text-label-lg text-light-primary">
                <span>Browse {cat.label}</span>
                <ArrowRight className="w-4 h-4" aria-hidden="true" />
              </span>
            </Link>
          ))}
        </div>
      )}
    </ConsumerLayout>
  );
}
