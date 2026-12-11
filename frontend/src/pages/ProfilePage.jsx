import { useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, CheckCircle2, MapPin, Plus, ShieldCheck, Trash2 } from 'lucide-react';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import { getDashboardPathForRole, getRoleLabel, useAuth } from '../context/AuthContext';
import { changeUserPassword } from '../services/authService';

const BUSINESS_TYPES = [
  { value: 'bakery', label: 'Bakery' },
  { value: 'cafe', label: 'Café & Bistro' },
  { value: 'restaurant', label: 'Restaurant' },
  { value: 'grocery', label: 'Grocery Store' },
  { value: 'supermarket', label: 'Supermarket' },
  { value: 'other', label: 'Other Food Business' },
];

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();

  const [profileForm, setProfileForm] = useState({
    name: user?.name || '',
    phone: user?.phone || '',
    business_name: user?.producer_profile?.business_name || '',
    business_type: user?.producer_profile?.business_type || 'bakery',
    address: user?.producer_profile?.address || '',
  });
  const [savedLocations, setSavedLocations] = useState(
    user?.consumer_profile?.saved_locations || []
  );
  const [newLocation, setNewLocation] = useState({ label: '', address: '' });

  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });

  const [profileStatus, setProfileStatus] = useState({ type: '', message: '' });
  const [passwordStatus, setPasswordStatus] = useState({ type: '', message: '' });
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const handleAddLocation = () => {
    if (newLocation.label.trim().length < 1 || newLocation.address.trim().length < 2) {
      setProfileStatus({
        type: 'error',
        message: 'Please provide both a location label (e.g. Home) and address.',
      });
      return;
    }
    setSavedLocations((prev) => [
      ...prev,
      { label: newLocation.label.trim(), address: newLocation.address.trim() },
    ]);
    setNewLocation({ label: '', address: '' });
    setProfileStatus({ type: '', message: '' });
  };

  const handleRemoveLocation = (index) => {
    setSavedLocations((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileStatus({ type: '', message: '' });

    if (profileForm.name.trim().length < 2) {
      setProfileStatus({ type: 'error', message: 'Full name must be at least 2 characters.' });
      return;
    }

    const payload = {
      name: profileForm.name.trim(),
      phone: profileForm.phone.trim() || undefined,
    };

    if (user?.role === 'producer') {
      payload.business_name = profileForm.business_name.trim();
      payload.business_type = profileForm.business_type;
      payload.address = profileForm.address.trim();
    } else if (user?.role === 'consumer') {
      payload.saved_locations = savedLocations;
    }

    setSavingProfile(true);
    try {
      await updateProfile(payload);
      setProfileStatus({ type: 'success', message: 'Profile updated successfully.' });
    } catch (err) {
      setProfileStatus({
        type: 'error',
        message: err.message || 'Unable to update profile.',
      });
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPasswordStatus({ type: '', message: '' });

    if (!passwordForm.current_password) {
      setPasswordStatus({ type: 'error', message: 'Please enter your current password.' });
      return;
    }
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setPasswordStatus({ type: 'error', message: 'New passwords do not match.' });
      return;
    }

    setSavingPassword(true);
    try {
      const res = await changeUserPassword({
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password,
      });
      setPasswordStatus({ type: 'success', message: res.message || 'Password updated.' });
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
    } catch (err) {
      setPasswordStatus({
        type: 'error',
        message: err.message || 'Unable to update password.',
      });
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      <main className="flex-1 max-w-4xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section flex flex-col gap-gutter-xl">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div className="flex flex-col gap-gutter-xs">
            <div className="inline-flex items-center gap-gutter-xs self-start px-gutter-md py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
              <ShieldCheck className="w-4 h-4" aria-hidden="true" />
              <span>{getRoleLabel(user?.role)}</span>
            </div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">
              Account &amp; Profile Management
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Signed in as <span className="font-mono text-body-sm">{user?.email}</span>
            </p>
          </div>

          <Link
            to={getDashboardPathForRole(user?.role)}
            className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-surface-container-low text-light-primary border border-light-outline-variant font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
          >
            Back to Dashboard
          </Link>
        </div>

        {/* Profile Form Card */}
        <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]">
          <form onSubmit={handleProfileSave} className="flex flex-col gap-gutter-md">
            <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Profile Details
              </h2>
              {user?.role === 'producer' && user?.producer_profile && (
                <span className="px-gutter-md py-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/50 font-body text-label-md capitalize">
                  Verification: {user.producer_profile.verification_status}
                </span>
              )}
            </div>

            {profileStatus.message && (
              <div
                role={profileStatus.type === 'error' ? 'alert' : 'status'}
                className={`flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 font-body text-body-sm border ${
                  profileStatus.type === 'error'
                    ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
                    : 'bg-light-secondary-container/50 text-light-on-secondary-container border-light-secondary/30'
                }`}
              >
                {profileStatus.type === 'error' ? (
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                ) : (
                  <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
                )}
                <span>{profileStatus.message}</span>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="profile-name" className="font-body text-label-md text-light-on-surface">
                  Full Name
                </label>
                <input
                  id="profile-name"
                  type="text"
                  value={profileForm.name}
                  onChange={(e) => setProfileForm({ ...profileForm, name: e.target.value })}
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                />
              </div>

              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="profile-phone" className="font-body text-label-md text-light-on-surface">
                  Phone Number
                </label>
                <input
                  id="profile-phone"
                  type="tel"
                  value={profileForm.phone}
                  onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                />
              </div>
            </div>

            {user?.role === 'producer' && (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="profile-biz-name" className="font-body text-label-md text-light-on-surface">
                      Business Name
                    </label>
                    <input
                      id="profile-biz-name"
                      type="text"
                      value={profileForm.business_name}
                      onChange={(e) =>
                        setProfileForm({ ...profileForm, business_name: e.target.value })
                      }
                      className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                    />
                  </div>
                  <div className="flex flex-col gap-gutter-xs">
                    <label htmlFor="profile-biz-type" className="font-body text-label-md text-light-on-surface">
                      Business Type
                    </label>
                    <select
                      id="profile-biz-type"
                      value={profileForm.business_type}
                      onChange={(e) =>
                        setProfileForm({ ...profileForm, business_type: e.target.value })
                      }
                      className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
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
                  <label htmlFor="profile-address" className="font-body text-label-md text-light-on-surface">
                    Business Address
                  </label>
                  <textarea
                    id="profile-address"
                    rows={2}
                    value={profileForm.address}
                    onChange={(e) => setProfileForm({ ...profileForm, address: e.target.value })}
                    className="px-3.5 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-body-md focus:border-light-secondary focus:ring-light-secondary"
                  />
                </div>
              </>
            )}

            {user?.role === 'consumer' && (
              <div className="pt-gutter-sm border-t border-light-outline-variant/40 flex flex-col gap-gutter-sm">
                <h3 className="font-headline text-title-md text-light-on-surface">
                  Saved Pickup Neighborhoods
                </h3>
                {savedLocations.length > 0 && (
                  <ul className="flex flex-col gap-gutter-xs">
                    {savedLocations.map((loc, index) => (
                      <li
                        key={`${loc.label}-${index}`}
                        className="flex items-center justify-between gap-gutter-sm px-gutter-md py-2 rounded-lg bg-light-surface-container-low border border-light-outline-variant/40"
                      >
                        <div className="flex items-center gap-gutter-sm">
                          <MapPin className="w-4 h-4 text-light-secondary shrink-0" aria-hidden="true" />
                          <span className="font-body text-label-md text-light-on-surface">{loc.label}:</span>
                          <span className="font-body text-body-sm text-light-on-surface-variant">
                            {loc.address}
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleRemoveLocation(index)}
                          aria-label={`Remove ${loc.label}`}
                          className="text-light-error hover:opacity-80"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-gutter-sm">
                  <input
                    type="text"
                    placeholder="Label (e.g. Home)"
                    value={newLocation.label}
                    onChange={(e) => setNewLocation({ ...newLocation, label: e.target.value })}
                    className="sm:col-span-4 px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
                  />
                  <input
                    type="text"
                    placeholder="Neighborhood or street address"
                    value={newLocation.address}
                    onChange={(e) => setNewLocation({ ...newLocation, address: e.target.value })}
                    className="sm:col-span-6 px-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
                  />
                  <button
                    type="button"
                    onClick={handleAddLocation}
                    className="sm:col-span-2 inline-flex items-center justify-center gap-1 px-3 py-2 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md"
                  >
                    <Plus className="w-4 h-4" aria-hidden="true" />
                    <span>Add</span>
                  </button>
                </div>
              </div>
            )}

            <div className="pt-gutter-xs">
              <button
                type="submit"
                disabled={savingProfile}
                className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
              >
                {savingProfile ? 'Saving changes…' : 'Save Profile'}
              </button>
            </div>
          </form>
        </section>

        {/* Password Change Card */}
        <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]">
          <form onSubmit={handlePasswordChange} className="flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Change Password
            </h2>

            {passwordStatus.message && (
              <div
                role={passwordStatus.type === 'error' ? 'alert' : 'status'}
                className={`flex items-start gap-gutter-sm rounded-lg px-gutter-md py-3 font-body text-body-sm border ${
                  passwordStatus.type === 'error'
                    ? 'bg-light-error-container text-light-on-error-container border-light-error/30'
                    : 'bg-light-secondary-container/50 text-light-on-secondary-container border-light-secondary/30'
                }`}
              >
                <span>{passwordStatus.message}</span>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="pw-current" className="font-body text-label-md text-light-on-surface">
                  Current Password
                </label>
                <input
                  id="pw-current"
                  type="password"
                  value={passwordForm.current_password}
                  onChange={(e) =>
                    setPasswordForm({ ...passwordForm, current_password: e.target.value })
                  }
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                />
              </div>

              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="pw-new" className="font-body text-label-md text-light-on-surface">
                  New Password
                </label>
                <input
                  id="pw-new"
                  type="password"
                  value={passwordForm.new_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                />
              </div>

              <div className="flex flex-col gap-gutter-xs">
                <label htmlFor="pw-confirm" className="font-body text-label-md text-light-on-surface">
                  Confirm New Password
                </label>
                <input
                  id="pw-confirm"
                  type="password"
                  value={passwordForm.confirm_password}
                  onChange={(e) =>
                    setPasswordForm({ ...passwordForm, confirm_password: e.target.value })
                  }
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                />
              </div>
            </div>

            <div>
              <button
                type="submit"
                disabled={savingPassword}
                className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container disabled:opacity-60 transition-colors duration-state-change"
              >
                {savingPassword ? 'Updating password…' : 'Update Password'}
              </button>
            </div>
          </form>
        </section>
      </main>

      <Footer />
    </div>
  );
}
