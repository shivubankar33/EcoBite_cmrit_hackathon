import { Link, useLocation } from 'react-router-dom';
import {
  Compass,
  ChefHat,
  Grid,
  Heart,
  Home,
  Leaf,
  MapPin,
  PackageCheck,
  QrCode,
  ShoppingBag,
  User,
} from 'lucide-react';
import Footer from '../Footer';
import Navbar from '../Navbar';

const CONSUMER_TABS = [
  { to: '/consumer/home', match: ['/consumer/home', '/consumer/dashboard'], label: 'Home', icon: Home },
  { to: '/explore', match: ['/explore', '/consumer/explore'], label: 'Explore Food', icon: Compass },
  { to: '/consumer/categories', match: ['/consumer/categories'], label: 'Categories', icon: Grid },
  { to: '/consumer/nearby', match: ['/consumer/nearby'], label: 'Nearby Deals', icon: MapPin },
  { to: '/consumer/reservations', match: ['/consumer/reservations'], label: 'Reservations', icon: ShoppingBag },
  { to: '/consumer/orders', match: ['/consumer/orders'], label: 'My Orders', icon: PackageCheck },
  { to: '/consumer/favourites', match: ['/consumer/favourites'], label: 'Favourites', icon: Heart },
  { to: '/consumer/tickets', match: ['/consumer/tickets'], label: 'QR Tickets', icon: QrCode },
  { to: '/consumer/carbon', match: ['/consumer/carbon'], label: 'Carbon Savings', icon: Leaf },
  { to: '/consumer/recipes', match: ['/consumer/recipes'], label: 'Rescue Recipes', icon: ChefHat },
  { to: '/profile', match: ['/profile'], label: 'Profile', icon: User },
];

export default function ConsumerLayout({ title, subtitle, actions, children }) {
  const location = useLocation();

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      {/* Stitch Consumer Sub-Navigation Bar */}
      <div className="bg-light-surface-container-low border-b border-light-outline-variant/50">
        <div className="max-w-7xl mx-auto px-gutter-lg py-2.5 flex items-center gap-1.5 overflow-x-auto">
          {CONSUMER_TABS.map((tab) => {
            const Icon = tab.icon;
            const active =
              tab.match.includes(location.pathname) ||
              (tab.to === '/consumer/tickets' && location.pathname.startsWith('/consumer/tickets/'));
            return (
              <Link
                key={tab.to}
                to={tab.to}
                className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full font-body text-label-md whitespace-nowrap transition-colors duration-state-change ${
                  active
                    ? 'bg-light-primary text-light-on-primary shadow-sm'
                    : 'text-light-on-surface-variant hover:bg-light-surface-container-lowest hover:text-light-primary'
                }`}
              >
                <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span>{tab.label}</span>
              </Link>
            );
          })}
        </div>
      </div>

      <main className="flex-1 max-w-7xl w-full mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-lg">
        {(title || actions) && (
          <header className="flex flex-wrap items-center justify-between gap-gutter-md">
            <div>
              {title && <h1 className="font-headline text-headline-lg text-light-on-surface">{title}</h1>}
              {subtitle && (
                <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                  {subtitle}
                </p>
              )}
            </div>
            {actions && <div className="flex flex-wrap items-center gap-gutter-sm">{actions}</div>}
          </header>
        )}

        {children}
      </main>

      <Footer />
    </div>
  );
}
