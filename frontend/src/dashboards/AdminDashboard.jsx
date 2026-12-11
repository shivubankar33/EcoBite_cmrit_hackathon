import { useCallback, useEffect, useState } from 'react';
import { ShieldCheck, UserPlus } from 'lucide-react';
import AdminManagementPanel from '../components/admin/AdminManagementPanel';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import { useAuth } from '../context/AuthContext';
import {
  createAdminAccount,
  fetchAdminDashboard,
} from '../services/authService';

export default function AdminDashboard() {
  const { user } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState('');
  const [actionMessage, setActionMessage] = useState('');

  const [adminForm, setAdminForm] = useState({
    name: '',
    email: '',
    phone: '',
    password: '',
  });
  const [adminStatus, setAdminStatus] = useState({ type: '', message: '' });
  const [creatingAdmin, setCreatingAdmin] = useState(false);

  const loadDashboard = useCallback(async () => {
    try {
      const data = await fetchAdminDashboard();
      setDashboard(data);
      setError('');
    } catch (err) {
      setError(err.message || 'Unable to load admin oversight data.');
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleCreateAdmin = async (e) => {
    e.preventDefault();
    setAdminStatus({ type: '', message: '' });
    setCreatingAdmin(true);
    try {
      const created = await createAdminAccount({
        name: adminForm.name.trim(),
        email: adminForm.email.trim(),
        phone: adminForm.phone.trim() || undefined,
        password: adminForm.password,
      });
      setAdminStatus({
        type: 'success',
        message: `Admin account created for ${created.email}.`,
      });
      setAdminForm({ name: '', email: '', phone: '', password: '' });
      await loadDashboard();
    } catch (err) {
      setAdminStatus({
        type: 'error',
        message: err.message || 'Unable to create administrator account.',
      });
    } finally {
      setCreatingAdmin(false);
    }
  };

  const stats = dashboard?.stats;

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      <main className="flex-1 max-w-6xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section flex flex-col gap-gutter-xl">
        <div className="flex flex-col gap-gutter-xs">
          <div className="inline-flex items-center gap-gutter-sm self-start px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
            <ShieldCheck className="w-4 h-4" aria-hidden="true" />
            <span>Admin &amp; Oversight Console</span>
          </div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            EcoBite Platform Administration
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Signed in as administrator <span className="font-mono text-body-sm">{user?.email}</span>
          </p>
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container border border-light-error/30 font-body text-body-sm"
          >
            {error}
          </div>
        )}

        {actionMessage && (
          <div
            role="status"
            className="rounded-lg px-gutter-md py-3 bg-light-secondary-container/60 text-light-on-secondary-container border border-light-secondary/30 font-body text-body-sm"
          >
            {actionMessage}
          </div>
        )}

        {/* Stats Row */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-gutter-md">
          {[
            { label: 'Total Users', value: stats?.total_users ?? '—' },
            { label: 'Consumers', value: stats?.consumers ?? '—' },
            { label: 'Producers', value: stats?.producers ?? '—' },
            { label: 'Admins', value: stats?.admins ?? '—' },
            { label: 'Active Listings', value: stats?.active_listings ?? '—' },
            { label: 'Completed Reservations', value: stats?.completed_reservations ?? '—' },
            { label: 'Completed Transactions', value: stats?.completed_transactions ?? '—' },
            { label: 'Total Payments', value: stats?.total_payments ?? '—' },
            {
              label: 'Food Rescued (kg)',
              value: stats ? Number(stats.total_food_rescued_kg).toFixed(2) : '—',
            },
            {
              label: 'Estimated CO₂e Avoided (kg)',
              value: stats ? Number(stats.estimated_co2e_avoided_kg).toFixed(2) : '—',
            },
            { label: 'Pending Reviews', value: stats?.pending_verifications ?? '—' },
          ].map((item) => (
            <div
              key={item.label}
              className="bg-light-surface-container-lowest rounded-xl p-gutter-lg border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]"
            >
              <p className="font-body text-label-md text-light-on-surface-variant">{item.label}</p>
              <p className="font-mono text-headline-lg text-light-primary mt-1">{item.value}</p>
            </div>
          ))}
        </div>

        {dashboard?.impact && (
          <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-lg">
            <div>
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Platform Sustainability Impact
              </h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                {dashboard.impact.data_mode} · {dashboard.impact.estimation_basis}
              </p>
              <p className="font-body text-label-sm text-light-on-surface-variant mt-1">
                Source: {dashboard.impact.emission_factor_source} ·{' '}
                {dashboard.impact.emission_factor_version} ·{' '}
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

            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-gutter-md">
              {[
                {
                  label: 'Food Rescued (estimated weight)',
                  value: `${Number(dashboard.impact.total_rescued_food_kg).toFixed(2)} kg`,
                },
                { label: 'Completed Pickups', value: dashboard.impact.completed_pickups },
                {
                  label: 'Estimated CO₂e Avoided',
                  value: `${Number(dashboard.impact.estimated_co2e_avoided_kg).toFixed(2)} kg`,
                },
                {
                  label: 'Participating Producers',
                  value: dashboard.impact.participating_producers,
                },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-xl p-gutter-lg bg-light-surface-container-low"
                >
                  <p className="font-body text-label-md text-light-on-surface-variant">
                    {item.label}
                  </p>
                  <p className="font-mono text-headline-md text-light-primary mt-1">
                    {item.value}
                  </p>
                </div>
              ))}
            </div>

            {dashboard.impact.impact_unavailable_count > 0 && (
              <p className="font-body text-body-sm text-light-on-surface-variant">
                CO₂e estimate unavailable for {dashboard.impact.impact_unavailable_count} completed
                pickup(s) because the required weight or food-type match was missing.
              </p>
            )}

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
                  {(dashboard.impact.monthly_impact || []).map((month) => (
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
        )}

        <AdminManagementPanel />

        {/* Secure Admin Provisioning Form */}
        <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
          <div className="flex items-center gap-gutter-sm">
            <UserPlus className="w-5 h-5 text-light-primary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Provision New Admin Account
            </h2>
          </div>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Admin accounts can only be created by an authenticated administrator or via the server-side
            administrative CLI.
          </p>

          {adminStatus.message && (
            <div
              role={adminStatus.type === 'error' ? 'alert' : 'status'}
              className={`rounded-lg px-gutter-md py-3 font-body text-body-sm border ${
                adminStatus.type === 'error'
                  ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
                  : 'bg-light-secondary-container/60 text-light-on-secondary-container border-light-secondary/30'
              }`}
            >
              {adminStatus.message}
            </div>
          )}

          <form onSubmit={handleCreateAdmin} className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <input
              type="text"
              placeholder="Admin full name"
              required
              value={adminForm.name}
              onChange={(e) => setAdminForm({ ...adminForm, name: e.target.value })}
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
            <input
              type="email"
              placeholder="Admin email address"
              required
              value={adminForm.email}
              onChange={(e) => setAdminForm({ ...adminForm, email: e.target.value })}
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
            <input
              type="tel"
              placeholder="Phone (optional)"
              value={adminForm.phone}
              onChange={(e) => setAdminForm({ ...adminForm, phone: e.target.value })}
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
            <input
              type="password"
              placeholder="Strong password (8+ chars, upper/lower/digit)"
              required
              value={adminForm.password}
              onChange={(e) => setAdminForm({ ...adminForm, password: e.target.value })}
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
            <div className="sm:col-span-2">
              <button
                type="submit"
                disabled={creatingAdmin}
                className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
              >
                {creatingAdmin ? 'Creating Admin…' : 'Create Admin Account'}
              </button>
            </div>
          </form>
        </section>
      </main>

      <Footer />
    </div>
  );
}
