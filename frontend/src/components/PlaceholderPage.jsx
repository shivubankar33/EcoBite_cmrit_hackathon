import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import Navbar from './Navbar';
import Footer from './Footer';

export default function PlaceholderPage({ badge, title, description, plannedModules = [] }) {
  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />
      <main className="flex-1 max-w-4xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section flex flex-col gap-gutter-lg">
        <div className="inline-flex items-center gap-gutter-sm self-start px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
          <span>{badge}</span>
        </div>

        <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col gap-gutter-md">
          <h1 className="font-headline text-headline-lg text-light-on-surface">{title}</h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">{description}</p>

          {plannedModules.length > 0 && (
            <div className="pt-gutter-sm border-t border-light-outline-variant/40 flex flex-col gap-gutter-sm">
              <h2 className="font-headline text-title-md text-light-on-surface">
                Scaffolded Route — Pending Feature Implementation
              </h2>
              <ul className="list-disc list-inside font-body text-body-md text-light-on-surface-variant flex flex-col gap-gutter-xs">
                {plannedModules.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="pt-gutter-sm">
            <Link
              to="/"
              className="inline-flex items-center gap-gutter-sm px-gutter-lg py-2.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
            >
              <ArrowLeft className="w-4 h-4" aria-hidden="true" />
              <span>Back to EcoBite Home</span>
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
