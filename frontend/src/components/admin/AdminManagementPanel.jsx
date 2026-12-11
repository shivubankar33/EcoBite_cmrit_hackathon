import { useCallback, useEffect, useState } from 'react';
import {
  createAdminNgo,
  fetchAdminAuditLogs,
  fetchAdminListings,
  fetchAdminNgos,
  fetchAdminProducerListings,
  fetchAdminProducers,
  fetchAdminReports,
  fetchAdminReservations,
  fetchAdminUsers,
  moderateAdminReport,
  removeAdminListing,
  updateAdminNgo,
  updateAdminNgoVerification,
  updateAdminUserStatus,
} from '../../services/adminService';
import { updateProducerVerification } from '../../services/authService';

const TABS = [
  ['users', 'Users'],
  ['producers', 'Producers'],
  ['listings', 'Listings'],
  ['reports', 'Reports'],
  ['reservations', 'Reservations & Payments'],
  ['ngos', 'NGOs'],
  ['audit', 'Audit Log'],
];

const cardClass =
  'bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md';
const inputClass =
  'px-3 py-2 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm';
const buttonClass =
  'px-3 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant font-body text-label-sm hover:border-light-primary disabled:opacity-60';

function TableMessage({ loading, error, empty }) {
  if (loading) return <p className="font-body text-body-sm text-light-on-surface-variant">Loading records…</p>;
  if (error) return <p role="alert" className="font-body text-body-sm text-light-error">{error}</p>;
  if (empty) return <p className="font-body text-body-sm text-light-on-surface-variant">{empty}</p>;
  return null;
}

export default function AdminManagementPanel() {
  const [tab, setTab] = useState('users');
  const [queryInput, setQueryInput] = useState('');
  const [query, setQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [activeFilter, setActiveFilter] = useState('');
  const [listingFilter, setListingFilter] = useState('all');
  const [reportFilter, setReportFilter] = useState('open');
  const [reservationFilter, setReservationFilter] = useState('');
  const [paymentFilter, setPaymentFilter] = useState('');
  const [selectedProducer, setSelectedProducer] = useState(null);
  const [users, setUsers] = useState([]);
  const [producers, setProducers] = useState([]);
  const [listings, setListings] = useState([]);
  const [reports, setReports] = useState([]);
  const [reservations, setReservations] = useState([]);
  const [ngos, setNgos] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);
  const [ngoForm, setNgoForm] = useState({ organization_name: '', contact: '', address: '' });
  const [editingNgo, setEditingNgo] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'users') {
        const result = await fetchAdminUsers({
          q: query || undefined,
          role: roleFilter || undefined,
          is_active: activeFilter === '' ? undefined : activeFilter === 'active',
          limit: 100,
        });
        setUsers(result.users);
      } else if (tab === 'producers') {
        const result = await fetchAdminProducers({ q: query || undefined });
        setProducers(result);
        if (selectedProducer) {
          const producerListings = await fetchAdminProducerListings(selectedProducer, {
            status_filter: 'all',
          });
          setListings(producerListings.listings);
        } else {
          setListings([]);
        }
      } else if (tab === 'listings') {
        const result = await fetchAdminListings({
          status_filter: listingFilter,
          q: query || undefined,
        });
        setListings(result.listings);
      } else if (tab === 'reports') {
        const result = await fetchAdminReports({ status_filter: reportFilter });
        setReports(result.reports);
      } else if (tab === 'reservations') {
        const result = await fetchAdminReservations({
          reservation_status: reservationFilter || undefined,
          payment_status: paymentFilter || undefined,
          limit: 100,
        });
        setReservations(result.reservations);
      } else if (tab === 'ngos') {
        setNgos(await fetchAdminNgos({ q: query || undefined }));
      } else {
        const result = await fetchAdminAuditLogs();
        setAuditLogs(result.logs);
      }
    } catch (err) {
      setError(err.message || 'Unable to load administration records.');
    } finally {
      setLoading(false);
    }
  }, [
    activeFilter,
    listingFilter,
    paymentFilter,
    query,
    reportFilter,
    reservationFilter,
    roleFilter,
    selectedProducer,
    tab,
  ]);

  useEffect(() => {
    load();
  }, [load]);

  const runAction = async (action, successMessage) => {
    setSaving(true);
    setError('');
    setNotice('');
    try {
      await action();
      setNotice(successMessage);
      await load();
    } catch (err) {
      setError(err.message || 'The requested action could not be completed.');
    } finally {
      setSaving(false);
    }
  };

  const submitNgo = async (event) => {
    event.preventDefault();
    const payload = {
      organization_name: ngoForm.organization_name.trim(),
      contact: ngoForm.contact.trim(),
      address: ngoForm.address.trim(),
    };
    await runAction(async () => {
      if (editingNgo) {
        await updateAdminNgo(editingNgo, payload);
      } else {
        await createAdminNgo(payload);
      }
      setNgoForm({ organization_name: '', contact: '', address: '' });
      setEditingNgo(null);
    }, editingNgo ? 'NGO profile updated.' : 'NGO added for verification.');
  };

  const startNgoEdit = (ngo) => {
    setEditingNgo(ngo.id);
    setNgoForm({
      organization_name: ngo.organization_name,
      contact: ngo.contact,
      address: ngo.address,
    });
  };

  return (
    <section className={cardClass}>
      <div>
        <h2 className="font-headline text-headline-md text-light-on-surface">Marketplace Management</h2>
        <p className="font-body text-body-sm text-light-on-surface-variant">
          Review database-backed records and administrative actions.
        </p>
      </div>

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Admin management sections">
        {TABS.map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={`px-3 py-2 rounded-full font-body text-label-sm ${
              tab === id
                ? 'bg-light-primary text-light-on-primary'
                : 'bg-light-surface-container-low text-light-on-surface border border-light-outline-variant'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {notice && (
        <p role="status" className="rounded-lg px-gutter-md py-3 bg-light-secondary-container/60 text-light-on-secondary-container font-body text-body-sm">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-lg px-gutter-md py-3 bg-light-error-container text-light-on-error-container font-body text-body-sm">
          {error}
        </p>
      )}

      {['users', 'producers', 'listings', 'ngos'].includes(tab) && (
        <form
          className="flex flex-wrap items-center gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            setQuery(queryInput.trim());
          }}
        >
          <input
            aria-label="Search management records"
            className={inputClass}
            placeholder="Search by name, email or listing"
            value={queryInput}
            onChange={(event) => setQueryInput(event.target.value)}
          />
          <button className={buttonClass} type="submit">Search</button>
          {tab === 'users' && (
            <>
              <select aria-label="Filter users by role" className={inputClass} value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}>
                <option value="">All roles</option>
                <option value="consumer">Consumer</option>
                <option value="producer">Producer</option>
                <option value="admin">Admin</option>
                <option value="ngo">NGO</option>
              </select>
              <select aria-label="Filter users by status" className={inputClass} value={activeFilter} onChange={(event) => setActiveFilter(event.target.value)}>
                <option value="">All statuses</option>
                <option value="active">Active</option>
                <option value="suspended">Suspended</option>
              </select>
            </>
          )}
          {tab === 'listings' && (
            <select aria-label="Filter listings by status" className={inputClass} value={listingFilter} onChange={(event) => setListingFilter(event.target.value)}>
              <option value="all">All listings</option>
              <option value="active">Active</option>
              <option value="reported">Reported</option>
              <option value="expired">Expired</option>
              <option value="cancelled">Removed</option>
              <option value="sold_out">Sold out</option>
              <option value="draft">Draft</option>
            </select>
          )}
        </form>
      )}

      {tab === 'users' && (
        <div className="overflow-x-auto">
          <TableMessage loading={loading} error="" empty={!users.length && 'No users match these filters.'} />
          {!!users.length && (
            <table className="w-full text-left text-body-sm">
              <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">User</th><th className="py-2 pr-3">Role</th><th className="py-2 pr-3">Status</th><th className="py-2">Action</th></tr></thead>
              <tbody className="divide-y divide-light-outline-variant/30">
                {users.map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 pr-3"><p className="font-semibold">{item.name}</p><p className="text-light-on-surface-variant">{item.email}</p></td>
                    <td className="py-3 pr-3 capitalize">{item.role}</td>
                    <td className="py-3 pr-3">{item.is_active ? 'Active' : 'Suspended'}</td>
                    <td className="py-3"><button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => updateAdminUserStatus(item.id, !item.is_active), `Account ${item.is_active ? 'suspended' : 'reactivated'}.`)}>{item.is_active ? 'Suspend' : 'Reactivate'}</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === 'producers' && (
        <>
          <div className="overflow-x-auto">
            <TableMessage loading={loading} error="" empty={!producers.length && 'No producer profiles found.'} />
            {!!producers.length && (
              <table className="w-full text-left text-body-sm">
                <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">Business</th><th className="py-2 pr-3">Owner</th><th className="py-2 pr-3">Listings</th><th className="py-2 pr-3">Verification</th><th className="py-2">Actions</th></tr></thead>
                <tbody className="divide-y divide-light-outline-variant/30">
                  {producers.map((producer) => (
                    <tr key={producer.id}>
                      <td className="py-3 pr-3"><p className="font-semibold">{producer.business_name}</p><p className="text-light-on-surface-variant">{producer.address}</p></td>
                      <td className="py-3 pr-3">{producer.owner_name}<br /><span className="text-light-on-surface-variant">{producer.owner_email}</span></td>
                      <td className="py-3 pr-3">{producer.listings_count}</td>
                      <td className="py-3 pr-3 capitalize">{producer.verification_status}</td>
                      <td className="py-3">
                        <div className="flex flex-wrap gap-1">
                          <button type="button" className={buttonClass} onClick={() => setSelectedProducer(selectedProducer === producer.id ? null : producer.id)}>
                            {selectedProducer === producer.id ? 'Hide listings' : 'View listings'}
                          </button>
                          <button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => updateProducerVerification(producer.id, 'verified'), 'Producer verified.')}>Verify</button>
                          <button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => updateProducerVerification(producer.id, 'rejected'), 'Producer verification rejected.')}>Reject</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          {selectedProducer && (
            <div className="rounded-lg border border-light-outline-variant/50 p-gutter-md">
              <h3 className="font-body text-title-sm mb-2">Producer listings</h3>
              <TableMessage loading={loading} error="" empty={!listings.length && 'This producer has no listings.'} />
              {!!listings.length && <ListingTable listings={listings} loading={loading} onRemove={(id) => runAction(() => removeAdminListing(id), 'Listing removed.')} />}
            </div>
          )}
        </>
      )}

      {tab === 'listings' && (
        <>
          <TableMessage loading={loading} error="" empty={!listings.length && 'No listings match these filters.'} />
          {!!listings.length && <ListingTable listings={listings} loading={loading} onRemove={(id) => runAction(() => removeAdminListing(id), 'Listing removed.')} />}
        </>
      )}

      {tab === 'reports' && (
        <>
          <select aria-label="Filter reports" className={`${inputClass} self-start`} value={reportFilter} onChange={(event) => setReportFilter(event.target.value)}>
            <option value="open">Open reports</option>
            <option value="reviewed">Reviewed</option>
            <option value="dismissed">Dismissed</option>
            <option value="removed">Removed listings</option>
            <option value="all">All reports</option>
          </select>
          <TableMessage loading={loading} error="" empty={!reports.length && 'No listing reports found.'} />
          {!!reports.length && (
            <div className="grid gap-gutter-md">
              {reports.map((report) => (
                <article key={report.id} className="rounded-lg border border-light-outline-variant/50 p-gutter-md">
                  <div className="flex flex-wrap justify-between gap-2">
                    <h3 className="font-body text-title-sm">{report.food_name} · {report.producer_name}</h3>
                    <span className="font-body text-label-sm capitalize">{report.status}</span>
                  </div>
                  <p className="mt-1 font-body text-body-sm text-light-on-surface-variant">{report.reason}</p>
                  <p className="mt-1 font-body text-label-sm text-light-on-surface-variant">Reported by {report.reporter_name} ({report.reporter_email}) · {new Date(report.created_at).toLocaleString()}</p>
                  {report.admin_note && <p className="mt-1 font-body text-body-sm">Admin note: {report.admin_note}</p>}
                  {report.status === 'open' && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => moderateAdminReport(report.id, { decision: 'review' }), 'Report marked reviewed.')}>Mark reviewed</button>
                      <button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => moderateAdminReport(report.id, { decision: 'dismiss' }), 'Report dismissed.')}>Dismiss</button>
                      <button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => moderateAdminReport(report.id, { decision: 'remove' }), 'Listing removed and report resolved.')}>Remove listing</button>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </>
      )}

      {tab === 'reservations' && (
        <>
          <div className="flex flex-wrap gap-2">
            <select aria-label="Filter reservations by pickup status" className={inputClass} value={reservationFilter} onChange={(event) => setReservationFilter(event.target.value)}>
              <option value="">All reservation statuses</option>
              <option value="pending">Pending</option><option value="confirmed">Confirmed</option><option value="redeemed">Picked up</option><option value="cancelled">Cancelled</option><option value="expired">Expired</option>
            </select>
            <select aria-label="Filter payments by status" className={inputClass} value={paymentFilter} onChange={(event) => setPaymentFilter(event.target.value)}>
              <option value="">All payment statuses</option>
              <option value="captured">Captured</option><option value="failed">Failed</option><option value="pending">Pending</option><option value="refunded">Refunded</option>
            </select>
          </div>
          <TableMessage loading={loading} error="" empty={!reservations.length && 'No reservations match these filters.'} />
          {!!reservations.length && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-body-sm">
                <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">Reservation</th><th className="py-2 pr-3">Consumer</th><th className="py-2 pr-3">Producer / Food</th><th className="py-2 pr-3">Payment</th><th className="py-2">Pickup</th></tr></thead>
                <tbody className="divide-y divide-light-outline-variant/30">
                  {reservations.map((item) => (
                    <tr key={item.id}>
                      <td className="py-3 pr-3">#{item.id}<br />{item.quantity} {item.quantity_unit}<br />₹{Number(item.total_amount).toFixed(2)}</td>
                      <td className="py-3 pr-3">{item.consumer_name}<br /><span className="text-light-on-surface-variant">{item.consumer_email}</span></td>
                      <td className="py-3 pr-3">{item.producer_name}<br />{item.food_name}</td>
                      <td className="py-3 pr-3 capitalize">{item.payment_status || '—'}{item.is_demo_payment ? ' · DEMO' : ''}{item.transaction_id && <><br /><span className="font-mono text-label-sm">{item.transaction_id}</span></>}</td>
                      <td className="py-3 capitalize">{item.reservation_status} / {item.pickup_status}{item.picked_up_at && <><br />{new Date(item.picked_up_at).toLocaleString()}</>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      {tab === 'ngos' && (
        <>
          <form onSubmit={submitNgo} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input required className={inputClass} placeholder="Organization name" value={ngoForm.organization_name} onChange={(event) => setNgoForm({ ...ngoForm, organization_name: event.target.value })} />
            <input required className={inputClass} placeholder="Contact" value={ngoForm.contact} onChange={(event) => setNgoForm({ ...ngoForm, contact: event.target.value })} />
            <input required className={inputClass} placeholder="Address" value={ngoForm.address} onChange={(event) => setNgoForm({ ...ngoForm, address: event.target.value })} />
            <div className="sm:col-span-3 flex gap-2">
              <button type="submit" disabled={saving} className={buttonClass}>{editingNgo ? 'Save NGO changes' : 'Add NGO'}</button>
              {editingNgo && <button type="button" className={buttonClass} onClick={() => { setEditingNgo(null); setNgoForm({ organization_name: '', contact: '', address: '' }); }}>Cancel edit</button>}
            </div>
          </form>
          <TableMessage loading={loading} error="" empty={!ngos.length && 'No NGOs registered.'} />
          {!!ngos.length && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-body-sm">
                <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">Organization</th><th className="py-2 pr-3">Contact</th><th className="py-2 pr-3">Verification</th><th className="py-2">Actions</th></tr></thead>
                <tbody className="divide-y divide-light-outline-variant/30">
                  {ngos.map((ngo) => (
                    <tr key={ngo.id}>
                      <td className="py-3 pr-3"><p className="font-semibold">{ngo.organization_name}</p><p className="text-light-on-surface-variant">{ngo.address}</p></td>
                      <td className="py-3 pr-3">{ngo.contact}</td>
                      <td className="py-3 pr-3 capitalize">{ngo.verification_status}</td>
                      <td className="py-3"><div className="flex flex-wrap gap-1"><button type="button" className={buttonClass} onClick={() => startNgoEdit(ngo)}>Edit</button><button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => updateAdminNgoVerification(ngo.id, 'verified'), 'NGO verified.')}>Verify</button><button type="button" disabled={saving} className={buttonClass} onClick={() => runAction(() => updateAdminNgoVerification(ngo.id, 'rejected'), 'NGO verification rejected.')}>Reject</button></div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      {tab === 'audit' && (
        <>
          <TableMessage loading={loading} error="" empty={!auditLogs.length && 'No administrative actions recorded yet.'} />
          {!!auditLogs.length && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-body-sm">
                <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">Time</th><th className="py-2 pr-3">Administrator</th><th className="py-2 pr-3">Action</th><th className="py-2">Details</th></tr></thead>
                <tbody className="divide-y divide-light-outline-variant/30">
                  {auditLogs.map((log) => (
                    <tr key={log.id}>
                      <td className="py-3 pr-3 whitespace-nowrap">{new Date(log.created_at).toLocaleString()}</td>
                      <td className="py-3 pr-3">{log.actor_email}</td>
                      <td className="py-3 pr-3">{log.action} · {log.entity_type} #{log.entity_id ?? '—'}</td>
                      <td className="py-3"><code className="whitespace-pre-wrap break-all">{JSON.stringify(log.details)}</code></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}

function ListingTable({ listings, loading, onRemove }) {
  return (
    <div className="overflow-x-auto">
      {!listings.length && !loading && <p className="font-body text-body-sm text-light-on-surface-variant">No listings found.</p>}
      {!!listings.length && (
        <table className="w-full text-left text-body-sm">
          <thead><tr className="border-b border-light-outline-variant/50 text-light-on-surface-variant"><th className="py-2 pr-3">Food listing</th><th className="py-2 pr-3">Available</th><th className="py-2 pr-3">Status</th><th className="py-2 pr-3">Open reports</th><th className="py-2">Action</th></tr></thead>
          <tbody className="divide-y divide-light-outline-variant/30">
            {listings.map((item) => (
              <tr key={item.id}>
                <td className="py-3 pr-3"><p className="font-semibold">{item.food_name}</p><p className="text-light-on-surface-variant">{item.business_name} · {item.category}</p></td>
                <td className="py-3 pr-3">{item.available_quantity} {item.quantity_unit}</td>
                <td className="py-3 pr-3 capitalize">{item.status}</td>
                <td className="py-3 pr-3">{item.open_report_count}</td>
                <td className="py-3">{item.status !== 'cancelled' && <button type="button" disabled={loading} className={buttonClass} onClick={() => onRemove(item.id)}>Remove</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
