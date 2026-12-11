import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="bg-light-surface-container-low border-t border-light-outline-variant/50 py-gutter-xl">
      <div className="max-w-7xl mx-auto px-gutter-lg grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-xl">
        <div className="flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-light-primary text-light-on-primary">
              <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                eco
              </span>
            </span>
            <span className="font-headline text-title-lg text-light-primary">EcoBite</span>
          </div>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Save Food. Save Money. Save Our Planet. Hyperlocal food deals powered by responsible AI.
          </p>
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <h3 className="font-headline text-title-md text-light-on-surface mb-gutter-xs">Marketplace</h3>
          <Link
            to="/explore"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Consumer Discovery
          </Link>
          <Link
            to="/producer/dashboard"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Producer Portal
          </Link>
          <Link
            to="/producer/add-food"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            AI Listing Workflow
          </Link>
          <Link
            to="/admin/dashboard"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Admin &amp; NGO Analytics
          </Link>
          <Link
            to="/admin/login"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Admin Portal Login
          </Link>
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <h3 className="font-headline text-title-md text-light-on-surface mb-gutter-xs">
            Sustainability
          </h3>
          <a
            href="/#impact"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Emission Factor Methodology
          </a>
          <a
            href="/#benefits"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Food Safety &amp; Producer Approval
          </a>
          <a
            href="/#benefits"
            className="font-body text-body-sm text-light-on-surface-variant hover:text-light-primary"
          >
            Partner Guidelines
          </a>
        </div>

        <div className="flex flex-col gap-gutter-xs">
          <h3 className="font-headline text-title-md text-light-on-surface mb-gutter-xs">Contact</h3>
          <p className="font-body text-body-sm text-light-on-surface-variant">hello@ecobite.example</p>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            partners@ecobite.example
          </p>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            100 Feet Rd, Indiranagar, Bengaluru
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-gutter-lg mt-gutter-xl pt-gutter-md border-t border-light-outline-variant/40 flex flex-wrap items-center justify-between gap-gutter-md font-body text-body-sm text-light-on-surface-variant">
        <span>© 2026 EcoBite Prototype. All impact figures shown are clearly marked sample data.</span>
        <span>AI image recognition assists drafting only and does not verify food safety or freshness.</span>
      </div>
    </footer>
  );
}
