import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, PlusCircle } from 'lucide-react';
import Footer from '../components/Footer';
import Navbar from '../components/Navbar';
import FoodListingForm from '../components/producer/FoodListingForm';

export default function ProducerAddFoodPage() {
  const navigate = useNavigate();

  const handleSuccess = (_saved, actionType) => {
    const targetFilter = actionType === 'published' ? 'listings' : 'listings';
    navigate(`/producer/dashboard?tab=${targetFilter}`, { replace: true });
  };

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <Navbar />

      <main className="flex-1 max-w-4xl w-full mx-auto px-gutter-lg py-gutter-xl md:py-section flex flex-col gap-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div className="flex flex-col gap-gutter-xs">
            <div className="inline-flex items-center gap-gutter-xs self-start px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
              <PlusCircle className="w-4 h-4" aria-hidden="true" />
              <span>Add Surplus Food</span>
            </div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">
              Create Surplus Food Listing
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Upload food photography, configure pricing and pickup windows, or create an
              AI-assisted draft for review before publishing.
            </p>
          </div>

          <Link
            to="/producer/dashboard"
            className="inline-flex items-center gap-gutter-xs px-gutter-lg py-2.5 rounded-full bg-light-surface-container-low text-light-primary border border-light-outline-variant font-body text-label-lg hover:bg-light-surface-container transition-colors"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Back to Producer Portal</span>
          </Link>
        </div>

        <section className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)]">
          <FoodListingForm onSuccess={handleSuccess} />
        </section>
      </main>

      <Footer />
    </div>
  );
}
