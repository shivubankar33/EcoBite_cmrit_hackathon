import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LogOut, Menu, User as UserIcon, X } from 'lucide-react';
import { getDashboardPathForRole, getRoleLabel, useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { isAuthenticated, user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = async () => {
    setMobileMenuOpen(false);
    await logout();
    navigate('/auth', { replace: true });
  };

  const dashboardPath = user ? getDashboardPathForRole(user.role) : '/explore';

  return (
    <header className="sticky top-0 z-40 bg-light-surface/95 border-b border-light-outline-variant/50">
      <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-md flex items-center justify-between gap-gutter-md">
        <Link
          to="/"
          className="flex items-center gap-gutter-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary rounded-md"
        >
          <span className="inline-flex items-center justify-center w-9 h-9 rounded-full bg-light-primary text-light-on-primary">
            <span className="material-symbols-outlined text-title-lg" aria-hidden="true">
              eco
            </span>
          </span>
          <span className="font-headline text-headline-sm text-light-primary">EcoBite</span>
        </Link>

        <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-gutter-lg">
          <a
            href="/#nearby-food"
            className="font-body text-label-lg text-light-on-surface-variant hover:text-light-primary transition-colors duration-state-change"
          >
            Nearby Food
          </a>
          <a
            href="/#benefits"
            className="font-body text-label-lg text-light-on-surface-variant hover:text-light-primary transition-colors duration-state-change"
          >
            Benefits
          </a>
          <a
            href="/#impact"
            className="font-body text-label-lg text-light-on-surface-variant hover:text-light-primary transition-colors duration-state-change"
          >
            Impact
          </a>
        </nav>

        <div className="flex items-center gap-gutter-sm">
          {isAuthenticated && user ? (
            <>
              <Link
                to={dashboardPath}
                className="hidden sm:inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-2 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md hover:opacity-90 transition-opacity duration-state-change"
              >
                <span>{getRoleLabel(user.role)}</span>
              </Link>
              <Link
                to="/profile"
                className="inline-flex items-center justify-center gap-gutter-xs px-3 sm:px-gutter-md py-2 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container-low transition-colors duration-state-change"
              >
                <UserIcon className="w-4 h-4" aria-hidden="true" />
                <span className="hidden sm:inline">{user.name.split(' ')[0]}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                aria-label="Log Out"
                className="inline-flex items-center justify-center gap-gutter-xs px-3 sm:px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary transition-colors duration-state-change"
              >
                <LogOut className="w-4 h-4" aria-hidden="true" />
                <span className="hidden sm:inline">Log Out</span>
              </button>
            </>
          ) : (
            <>
              <Link
                to="/auth"
                className="hidden sm:inline-flex items-center justify-center px-gutter-md py-2 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container-low transition-colors duration-state-change"
              >
                <span>Sign In</span>
              </Link>
              <Link
                to="/explore"
                data-component-id="button-primary"
                data-component-type="button"
                data-component-variant="primary"
                className="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary focus-visible:ring-offset-2 transition-colors duration-state-change ease-state-change"
              >
                <span>Explore Food</span>
              </Link>
            </>
          )}

          <button
            type="button"
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="md:hidden inline-flex items-center justify-center w-10 h-10 rounded-full border border-light-outline-variant bg-light-surface-container-lowest text-light-primary hover:bg-light-surface-container-low transition-colors duration-state-change"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" aria-hidden="true" /> : <Menu className="w-5 h-5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="md:hidden border-t border-light-outline-variant/50 bg-light-surface px-gutter-lg py-gutter-md flex flex-col gap-gutter-sm">
          <a
            href="/#nearby-food"
            onClick={() => setMobileMenuOpen(false)}
            className="py-2 font-body text-label-lg text-light-on-surface-variant hover:text-light-primary"
          >
            Nearby Food
          </a>
          <a
            href="/#benefits"
            onClick={() => setMobileMenuOpen(false)}
            className="py-2 font-body text-label-lg text-light-on-surface-variant hover:text-light-primary"
          >
            Benefits
          </a>
          <a
            href="/#impact"
            onClick={() => setMobileMenuOpen(false)}
            className="py-2 font-body text-label-lg text-light-on-surface-variant hover:text-light-primary"
          >
            Impact
          </a>
          {isAuthenticated && user ? (
            <Link
              to={dashboardPath}
              onClick={() => setMobileMenuOpen(false)}
              className="mt-1 inline-flex items-center justify-center px-gutter-md py-2.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md hover:opacity-90"
            >
              {getRoleLabel(user.role)} Dashboard
            </Link>
          ) : (
            <Link
              to="/auth"
              onClick={() => setMobileMenuOpen(false)}
              className="mt-1 inline-flex items-center justify-center px-gutter-md py-2.5 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container-low"
            >
              Sign In
            </Link>
          )}
        </div>
      )}
    </header>
  );
}
