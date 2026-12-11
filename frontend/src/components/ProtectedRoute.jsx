import { Link, Navigate, useLocation } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { getDashboardPathForRole, getRoleLabel, useAuth } from '../context/AuthContext';
import Navbar from './Navbar';
import Footer from './Footer';

export default function ProtectedRoute({ allowedRoles, children }) {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
        <Navbar />
        <main className="flex-1 flex items-center justify-center px-gutter-lg py-section">
          <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex items-center gap-gutter-md">
            <span className="inline-block w-5 h-5 rounded-full border-2 border-light-primary border-t-transparent animate-spin" />
            <span className="font-body text-body-md text-light-on-surface-variant">
              Verifying your EcoBite session…
            </span>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  if (!isAuthenticated) {
    const isAdminOnly = allowedRoles && allowedRoles.length === 1 && allowedRoles[0] === 'admin';
    return (
      <Navigate
        to={isAdminOnly ? '/admin/login' : '/auth'}
        state={{
          from: location,
          authRequired: true,
        }}
        replace
      />
    );
  }

  if (allowedRoles && allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    const dashboardPath = getDashboardPathForRole(user.role);
    return (
      <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
        <Navbar />
        <main className="flex-1 max-w-2xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section flex items-center">
          <div className="w-full bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-error/30 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
            <div className="inline-flex items-center gap-gutter-sm self-start px-gutter-md py-1.5 rounded-full bg-light-error-container text-light-on-error-container font-body text-label-md">
              <ShieldAlert className="w-4 h-4" aria-hidden="true" />
              <span>Access Restricted (403)</span>
            </div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">
              You don&apos;t have permission to view this page
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              You are currently signed in as <strong className="text-light-on-surface">{getRoleLabel(user.role)}</strong>{' '}
              (<span className="font-mono text-body-sm">{user.email}</span>). This route is restricted to{' '}
              {allowedRoles.map(getRoleLabel).join(', ')} accounts.
            </p>
            <div className="pt-gutter-sm flex flex-wrap gap-gutter-sm">
              <Link
                to={dashboardPath}
                className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
              >
                Go to My Dashboard
              </Link>
              <Link
                to="/"
                className="inline-flex items-center justify-center px-gutter-lg py-2.5 rounded-full bg-light-surface-container-low text-light-on-surface border border-light-outline-variant font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
              >
                Back to Home
              </Link>
            </div>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  return children;
}
