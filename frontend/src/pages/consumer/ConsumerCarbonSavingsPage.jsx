import { useEffect, useState } from 'react';
import { Leaf } from 'lucide-react';
import ConsumerLayout from '../../components/consumer/ConsumerLayout';
import { fetchConsumerCarbonImpact } from '../../services/consumerService';

export default function ConsumerCarbonSavingsPage() {
  const [impact, setImpact] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    fetchConsumerCarbonImpact()
      .then((data) => {
        if (active) setImpact(data);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load carbon savings.');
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
      title="Carbon Savings & Sustainability Impact"
      subtitle={
        impact?.estimation_basis ||
        'Estimated food-production emissions avoided by successfully completed food rescues.'
      }
    >
      {impact?.data_mode && (
        <p
          role="status"
          className="rounded-lg px-gutter-md py-2 bg-light-surface-container-low text-light-on-surface-variant font-body text-label-md"
        >
          {impact.data_mode} · Figures are estimates, not direct measurements.
        </p>
      )}
      {impact?.emission_factor_source && (
        <p className="font-body text-body-sm text-light-on-surface-variant">
          Source: {impact.emission_factor_source} · {impact.emission_factor_version} ·{' '}
          <a
            href="https://ourworldindata.org/grapher/ghg-per-kg-poore"
            target="_blank"
            rel="noreferrer"
            className="text-light-primary underline"
          >
            View dataset
          </a>
        </p>
      )}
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
          Calculating environmental impact…
        </p>
      ) : (
        <div className="flex flex-col gap-gutter-lg">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md">
            <div className="bg-light-primary text-light-on-primary rounded-xl p-gutter-lg shadow-[0_8px_24px_-6px_rgba(1,45,29,0.16)]">
              <p className="font-body text-label-md text-light-on-primary-container">
                Total CO₂e Avoided
              </p>
              <p className="font-mono text-headline-lg mt-1">
                {Number(impact?.total_co2e_saved_kg ?? 0).toFixed(2)} kg
              </p>
            </div>

            <div className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40">
              <p className="font-body text-label-md text-light-on-surface-variant">
                Food Weight Rescued (estimated)
              </p>
              <p className="font-mono text-headline-lg text-light-secondary mt-1">
                {Number(impact?.total_food_weight_kg ?? 0).toFixed(2)} kg
              </p>
            </div>

            <div className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40">
              <p className="font-body text-label-md text-light-on-surface-variant">
                Completed Purchases
              </p>
              <p className="font-mono text-headline-lg text-light-primary mt-1">
                {impact?.completed_pickups ?? 0}
              </p>
            </div>

            <div className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40">
              <p className="font-body text-label-md text-light-on-surface-variant">
                Total Money Saved
              </p>
              <p className="font-mono text-headline-lg text-light-secondary mt-1">
                ₹{Number(impact?.total_money_saved ?? 0).toFixed(2)}
              </p>
            </div>
          </div>

          {impact?.impact_unavailable_count > 0 && (
            <p className="font-body text-body-sm text-light-on-surface-variant">
              CO₂e could not be estimated for {impact.impact_unavailable_count} completed pickup(s)
              because measured mass or a documented food-type match was unavailable.
            </p>
          )}

          <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Monthly Sustainability History
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                    <th className="py-2.5 pr-4">Month</th>
                    <th className="py-2.5 pr-4">Completed pickups</th>
                    <th className="py-2.5 pr-4">Food rescued (estimated weight)</th>
                    <th className="py-2.5">Estimated CO₂e avoided</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                  {(impact?.monthly_impact || []).map((month) => (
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

          <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Completed Pickup History
            </h2>
            {!impact?.history?.length ? (
              <p className="font-body text-body-md text-light-on-surface-variant">
                No completed pickups yet. Reservations count only after producer verification.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                      <th className="py-2.5 pr-4">Completed</th>
                      <th className="py-2.5 pr-4">Food</th>
                      <th className="py-2.5 pr-4">Quantity</th>
                      <th className="py-2.5 pr-4">Rescued weight</th>
                      <th className="py-2.5">Estimated CO₂e</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                    {impact.history.map((item) => (
                      <tr key={item.reservation_id}>
                        <td className="py-3 pr-4">
                          {new Date(item.completed_at).toLocaleDateString()}
                        </td>
                        <td className="py-3 pr-4">{item.food_name}</td>
                        <td className="py-3 pr-4">
                          {item.source_quantity} {item.source_quantity_unit}
                        </td>
                        <td className="py-3 pr-4">
                          {item.rescued_weight_kg == null
                            ? 'Unavailable'
                            : `${Number(item.rescued_weight_kg).toFixed(2)} kg`}
                        </td>
                        <td className="py-3">
                          {item.estimated_co2e_kg == null
                            ? 'Unavailable'
                            : `${Number(item.estimated_co2e_kg).toFixed(2)} kg CO₂e`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
            <div className="flex items-center gap-2">
              <Leaf className="w-5 h-5 text-light-secondary" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Impact Breakdown by Food Category
              </h2>
            </div>

            {!impact?.categories?.length ? (
              <p className="font-body text-body-md text-light-on-surface-variant">
                {impact?.completed_pickups
                  ? 'No category estimates are available yet. Completed pickups need measured food mass and a documented food-type match.'
                  : 'Complete a pickup to start tracking verified food rescues and impact estimates.'}
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-light-outline-variant/50 font-body text-label-md text-light-on-surface-variant">
                      <th className="py-2.5 pr-4">Category</th>
                      <th className="py-2.5 pr-4">Pickups with estimate</th>
                      <th className="py-2.5 pr-4">Est. Weight</th>
                      <th className="py-2.5">CO₂e Avoided</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-light-outline-variant/30 font-body text-body-sm">
                    {impact.categories.map((cat) => (
                      <tr key={cat.category}>
                        <td className="py-3 pr-4 font-semibold">{cat.category_label}</td>
                        <td className="py-3 pr-4 font-mono">{cat.orders_count}</td>
                        <td className="py-3 pr-4 font-mono">
                          {Number(cat.rescued_weight_kg).toFixed(2)} kg
                        </td>
                        <td className="py-3 font-mono text-light-secondary">
                          {Number(cat.estimated_co2e_kg).toFixed(2)} kg CO₂e
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </ConsumerLayout>
  );
}
