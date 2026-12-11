import { Link } from 'react-router-dom';

export default function Navbar() {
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
        </div>
      </div>
    </header>
  );
}
