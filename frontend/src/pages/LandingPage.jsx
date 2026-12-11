import { useState } from 'react';
import { Link } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';

const SAMPLE_DEALS = [
  {
    id: 'bakery-box',
    category: 'bakery',
    title: 'Artisan Bakery Deal Box',
    vendor: 'Hearth & Grain Bakery · 3 boxes left',
    description:
      'Assorted sourdough loaves, butter croissants, and cardamom buns baked this morning.',
    discount: '-55% Off',
    distance: '0.4 km',
    pickup: 'Pickup 17:30–19:00',
    co2e: '~1.8 kg CO₂e',
    price: '₹149',
    originalPrice: '₹330',
    image:
      'https://lh3.googleusercontent.com/aida/ALJJyrAng6Da72UtSH3BOo3GFaBokkq7aFzpS-sXuMBwKzEiBrtf5cuUGno4Rfh3YENo6B8kYoDuxnKldd1KKIby_C69h2Qr9_OkwHcDGwmNPvGpxuhXchSYHlrjPTG2MUxx7gEVcxT2vGVGG-Dy7m3d9n7Mb-qH-v8DRefJ2F0x14mhQW1WD249EY0U4Vgs07VI93Eh4AwbGIXMdKmDpdI9OhDL0CPe3emYPziy-fJpgtQuJrddVSRa-CoidWo7wA',
    alt: 'Kraft bakery box with croissants and sourdough bread',
  },
  {
    id: 'produce-crate',
    category: 'produce',
    title: 'Organic Produce Deal Crate',
    vendor: 'GreenLeaf Market · 5 crates left',
    description: 'Heirloom tomatoes, baby kale, avocados, and citrus ready for same-day cooking.',
    discount: '-50% Off',
    distance: '0.8 km',
    pickup: 'Pickup 18:00–20:00',
    co2e: '~2.4 kg CO₂e',
    price: '₹179',
    originalPrice: '₹359',
    image:
      'https://lh3.googleusercontent.com/aida/ALJJyrDML1u5LCsDyToUKf8jUPk6k_CD4l4SFH4R9dODpzW_iGRLKHzA7P8sH7F6j-RyE-ksd5yRGwWHR39oysikBprt-lVekWzg1i2xoPd8nz4EFhLcsf-g8fFHpK52Rtjl3F8N-ePrZnmsUTDSSxlGKz-YwtDsfjQ3F4BIAOa1Sj2u2YeU_Bjq_Pfuyztk9BQNCl5vV9d0VbCcgegjdybes_c0qhxmsrUC1Nx_IEwh6bY2GxH3zr8wVoN_Havr0CisUQ',
    alt: 'Wooden crate with fresh organic tomatoes, greens, and lemons',
  },
  {
    id: 'bistro-bowl',
    category: 'cafe',
    title: 'Bistro Harvest Bowl Deal',
    vendor: 'Roast & Bloom Café · 2 packs left',
    description:
      'Two freshly prepared seasonal grain bowls and herb-roasted vegetables in compostable packs.',
    discount: '-60% Off',
    distance: '1.1 km',
    pickup: 'Pickup 16:30–18:00',
    co2e: '~2.1 kg CO₂e',
    price: '₹199',
    originalPrice: '₹499',
    image:
      'https://lh3.googleusercontent.com/aida/ALJJyrAiwyUCjHeOR0QnTiHiMdctJusebsdO7aDZy873Sj72mulTW59_wnyI3EcAVDrqASPKHrNnIb4Ncv-0Q4bjSYNP3tj0Vyv-Q3FtJZPgkuHw4TKZD21EXCm7dKB0iF3ywXCArXBvUhHcUnC2qqbcVQqHzaW78v339midCIcdjShs7yRRFpOBMfjwZ_DLCFNrEDArCgvkl8rnCM3u5DDuJowk-Nj-mOMEN9llzE94P8eE5MScShnVIHbtee0eVbE',
    alt: 'Fresh café grain bowls and sourdough toast in compostable containers',
  },
];

const CATEGORY_FILTERS = [
  { id: 'all', label: 'All Nearby' },
  { id: 'bakery', label: 'Bakery' },
  { id: 'produce', label: 'Produce' },
  { id: 'cafe', label: 'Café & Bistro' },
];

export default function LandingPage() {
  const [selectedCategory, setSelectedCategory] = useState('all');

  const visibleDeals =
    selectedCategory === 'all'
      ? SAMPLE_DEALS
      : SAMPLE_DEALS.filter((deal) => deal.category === selectedCategory);

  return (
    <div className="min-h-[1024px] flex flex-col" data-stitch-vh="min-h-[1024px]===min-h-screen">
      <Navbar />

      <main id="top" className="flex-1">
        {/* Hero Section */}
        <section className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl md:py-section">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-center">
            <div className="lg:col-span-6 flex flex-col gap-gutter-lg">
              <div className="inline-flex items-center gap-gutter-sm self-start px-gutter-md py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                  compost
                </span>
                <span className="font-body text-label-md">AI-Powered Hyperlocal Food Rescue</span>
              </div>

              <h1
                data-component-id="typography-display"
                data-component-type="typography"
                data-component-variant="display"
                className="font-headline text-display-lg-mobile md:text-display-lg text-light-on-surface text-balance"
              >
                Save Food. Save Money. Save Our Planet.
              </h1>

              <p
                data-component-id="typography-body"
                data-component-type="typography"
                data-component-variant="body"
                className="font-body text-body-lg text-light-on-surface-variant max-w-prose text-pretty"
              >
                EcoBite connects local restaurants, bakeries, cafés, and grocery stores with nearby
                neighbors to unlock fresh food deals before closing time—turning daily meals into
                affordable savings and measurable carbon reductions.
              </p>

              <div className="flex flex-wrap items-center gap-gutter-md">
                <Link
                  to="/explore"
                  data-component-id="button-with-icon"
                  data-component-type="button"
                  data-component-variant="with-icon"
                  className="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary focus-visible:ring-offset-2 transition-colors duration-state-change ease-state-change"
                >
                  <span className="material-symbols-outlined text-title-lg" aria-hidden="true">
                    explore
                  </span>
                  <span>Explore Deals</span>
                </Link>

                <Link
                  to="/auth"
                  data-component-id="button-secondary"
                  data-component-type="button"
                  data-component-variant="secondary"
                  className="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-body text-label-lg hover:bg-light-surface-container-low focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-secondary focus-visible:ring-offset-2 transition-colors duration-state-change ease-state-change"
                >
                  <span>Become a Partner</span>
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="relative rounded-xl overflow-hidden bg-light-surface-container-low shadow-[0_12px_32px_-8px_rgba(1,45,29,0.12)]">
                <img
                  src="https://lh3.googleusercontent.com/aida/ALJJyrCAlw6s6Q_MoxbAynq1lhCD45VYhK5VKHaColjufRnonZS_Elb0LnXT7fX7GWbsQjiQ8y7v2XTDDtx4HzoMMzg28xYhtu32Q6kSobPy5C7b-GxnQTrNeFbx94f2XNvwmSNXmFSUZYruAze6eEOE9RbqBFNZeZl2UIbHNPr6D1Z2pEpSsi_P5qF8R9Kv6powH467w1KGzyNcDBPbTuK3TUMQtAx6qYPpHx84KomTX5LsTjzyCPcgTGtwxyA"
                  alt="Fresh sourdough loaves, pastries, and organic produce packed in kraft rescue bags at a sunlit neighborhood bakery"
                  className="w-full h-[360px] md:h-[440px] object-cover"
                />
                <div className="p-gutter-md bg-light-surface-container-lowest border-t border-light-outline-variant/40 flex flex-wrap items-center justify-between gap-gutter-md">
                  <div className="flex items-center gap-gutter-sm">
                    <span className="inline-flex items-center justify-center w-9 h-9 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                      <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                        location_on
                      </span>
                    </span>
                    <div>
                      <p className="font-headline text-title-md text-light-on-surface">
                        18 active food deals within 2 km
                      </p>
                      <p className="font-body text-body-sm text-light-on-surface-variant">
                        Sample prototype view · Pickup windows today 17:00–20:30
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center px-gutter-sm py-1 rounded-full bg-light-surface-container-high text-light-on-surface-variant font-mono text-mono-sm tabular-nums">
                    ~2.5 kg CO₂e / kg food
                  </span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Environmental Impact Statistics (Sample Prototype Data) */}
        <section
          id="impact"
          className="bg-light-surface-container-low border-y border-light-outline-variant/50 py-gutter-xl"
        >
          <div className="max-w-7xl mx-auto px-gutter-lg flex flex-col gap-gutter-lg">
            <div className="flex flex-wrap items-center justify-between gap-gutter-md">
              <div>
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Estimated Environmental Impact
                </h2>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Carbon savings are estimated using a documented food-waste emission factor (~2.5 kg
                  CO₂e avoided per kg of food saved).
                </p>
              </div>
              <span
                data-component-id="badge-status-sample"
                data-component-type="badge"
                data-component-variant="status"
                role="status"
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-1.5 rounded-full bg-light-surface-container-high text-light-on-surface-variant font-body text-label-md"
              >
                <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                  science
                </span>
                <span>Sample Prototype Data</span>
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md items-stretch">
              <div className="bg-light-surface-container-lowest rounded-lg p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface-variant">
                  Meals Saved via Deals
                </span>
                <span className="font-headline text-display-md-mobile md:text-display-md text-light-primary tabular-nums">
                  12,480
                </span>
                <span className="font-body text-body-sm text-light-secondary">
                  Sample neighborhood total
                </span>
              </div>

              <div className="bg-light-surface-container-lowest rounded-lg p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface-variant">
                  Estimated CO₂e Avoided
                </span>
                <span className="font-headline text-display-md-mobile md:text-display-md text-light-secondary tabular-nums">
                  18.7 t
                </span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  Based on ~7,480 kg food diverted
                </span>
              </div>

              <div className="bg-light-surface-container-lowest rounded-lg p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface-variant">
                  Verified Local Partners
                </span>
                <span className="font-headline text-display-md-mobile md:text-display-md text-light-primary tabular-nums">
                  84
                </span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  Bakeries, cafés &amp; grocers
                </span>
              </div>

              <div className="bg-light-surface-container-lowest rounded-lg p-gutter-lg border border-light-outline-variant/40 flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface-variant">
                  Avg. Consumer Savings
                </span>
                <span className="font-headline text-display-md-mobile md:text-display-md text-light-primary tabular-nums">
                  58%
                </span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  Sample discount vs. retail price
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Featured Deals Near You */}
        <section
          id="nearby-food"
          className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl md:py-section flex flex-col gap-gutter-xl"
        >
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-gutter-md">
            <div className="flex flex-col gap-gutter-xs">
              <h2 className="font-headline text-headline-lg text-light-on-surface">
                Featured Deals Near You
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                Sample local deals available for same-day pickup. Grab online and verify with your QR
                pickup ticket.
              </p>
            </div>

            <div
              className="flex flex-wrap items-center gap-gutter-sm"
              role="tablist"
              aria-label="Filter food deals by category"
            >
              {CATEGORY_FILTERS.map((category) => {
                const isActive = selectedCategory === category.id;
                return (
                  <button
                    key={category.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    onClick={() => setSelectedCategory(category.id)}
                    className={
                      isActive
                        ? 'px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md transition-colors duration-state-change'
                        : 'px-gutter-md py-2 rounded-full bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container-low transition-colors duration-state-change'
                    }
                  >
                    {category.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div id="listing-grid" className="grid grid-cols-1 md:grid-cols-3 gap-gutter-lg items-stretch">
            {visibleDeals.map((deal) => (
              <article
                key={deal.id}
                data-category={deal.category}
                data-component-id="card-action"
                data-component-type="card"
                data-component-variant="action"
                className="listing-card bg-light-surface-container-lowest rounded-lg overflow-hidden shadow-[0_4px_20px_-4px_rgba(1,45,29,0.08)] border border-light-outline-variant/40 flex flex-col justify-between"
              >
                <div>
                  <div className="relative h-52 bg-light-surface-container-low">
                    <img src={deal.image} alt={deal.alt} className="w-full h-full object-cover" />
                    <span className="absolute top-gutter-md left-gutter-md inline-flex items-center px-gutter-sm py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-md">
                      {deal.discount}
                    </span>
                    <span className="absolute top-gutter-md right-gutter-md inline-flex items-center gap-gutter-xs px-gutter-sm py-1 rounded-full bg-light-surface-container-lowest/95 text-light-on-surface font-mono text-mono-sm tabular-nums">
                      {deal.distance}
                    </span>
                  </div>
                  <div className="p-gutter-lg flex flex-col gap-gutter-sm">
                    <header className="flex items-start justify-between gap-gutter-sm">
                      <div>
                        <h3 className="font-headline text-title-lg text-light-on-surface">
                          {deal.title}
                        </h3>
                        <p className="font-body text-body-sm text-light-on-surface-variant">
                          {deal.vendor}
                        </p>
                      </div>
                    </header>
                    <p className="font-body text-body-md text-light-on-surface-variant">
                      {deal.description}
                    </p>
                    <div className="flex flex-wrap items-center gap-gutter-md pt-gutter-xs text-light-on-surface-variant font-body text-body-sm">
                      <span className="inline-flex items-center gap-gutter-xs">
                        <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                          schedule
                        </span>
                        {deal.pickup}
                      </span>
                      <span className="inline-flex items-center gap-gutter-xs text-light-secondary">
                        <span className="material-symbols-outlined text-title-md" aria-hidden="true">
                          eco
                        </span>
                        {deal.co2e}
                      </span>
                    </div>
                  </div>
                </div>
                <footer className="px-gutter-lg py-gutter-md border-t border-light-outline-variant/40 flex items-center justify-between gap-gutter-md">
                  <div className="flex items-baseline gap-gutter-sm">
                    <span className="font-mono text-title-lg text-light-primary tabular-nums">
                      {deal.price}
                    </span>
                    <span className="font-mono text-mono-sm text-light-on-surface-variant line-through tabular-nums">
                      {deal.originalPrice}
                    </span>
                  </div>
                  <Link
                    to="/explore"
                    className="inline-flex items-center justify-center px-gutter-md py-2 rounded-full bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container transition-colors duration-state-change"
                  >
                    <span>Grab Deal</span>
                  </Link>
                </footer>
              </article>
            ))}
          </div>
        </section>

        {/* Producer & Consumer Benefits */}
        <section id="benefits" className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl md:py-section">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-xl items-stretch">
            {/* Consumer Benefits */}
            <div className="bg-light-surface-container-lowest rounded-xl p-gutter-xl border border-light-outline-variant/40 shadow-[0_4px_20px_-4px_rgba(1,45,29,0.06)] flex flex-col justify-between gap-gutter-lg">
              <div className="flex flex-col gap-gutter-md">
                <div className="flex items-center gap-gutter-sm">
                  <span className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                    <span className="material-symbols-outlined text-title-lg" aria-hidden="true">
                      shopping_bag
                    </span>
                  </span>
                  <h2 className="font-headline text-headline-md text-light-on-surface">
                    For Consumers
                  </h2>
                </div>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Discover fresh local meals at a fraction of retail price while lowering household
                  food waste.
                </p>
                <ul className="flex flex-col gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>Save on daily bakery, café, and grocery deals nearby.</span>
                  </li>
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>
                      Interactive map with walking distances, directions, and live box counts.
                    </span>
                  </li>
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>AI Rescue Recipes tailored to the ingredients in your reserved box.</span>
                  </li>
                </ul>
              </div>
              <div>
                <a
                  href="#nearby-food"
                  className="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
                >
                  <span>Explore Deals</span>
                </a>
              </div>
            </div>

            {/* Producer Benefits */}
            <div
              id="partner"
              className="bg-light-primary text-light-on-primary rounded-xl p-gutter-xl shadow-[0_8px_28px_-6px_rgba(1,45,29,0.18)] flex flex-col justify-between gap-gutter-lg"
            >
              <div className="flex flex-col gap-gutter-md">
                <div className="flex items-center gap-gutter-sm">
                  <span className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-light-primary-container text-light-on-primary">
                    <span className="material-symbols-outlined text-title-lg" aria-hidden="true">
                      storefront
                    </span>
                  </span>
                  <h2 className="font-headline text-headline-md text-light-on-primary">
                    For Food Businesses
                  </h2>
                </div>
                <p className="font-body text-body-md text-light-on-primary-container">
                  Turn end-of-day inventory into recovered revenue and verified sustainability
                  reporting.
                </p>
                <ul className="flex flex-col gap-gutter-sm font-body text-body-md text-light-on-primary">
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary-container text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>
                      Upload a photo for AI item detection and draft creation—you always review and
                      approve before publishing.
                    </span>
                  </li>
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary-container text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>
                      Smart discount recommendations based on remaining pickup time and your margin
                      rules.
                    </span>
                  </li>
                  <li className="flex items-start gap-gutter-sm">
                    <span
                      className="material-symbols-outlined text-light-secondary-container text-title-lg shrink-0"
                      aria-hidden="true"
                    >
                      check_circle
                    </span>
                    <span>Fast QR pickup verification, sales analytics, and CO₂e diversion dashboards.</span>
                  </li>
                </ul>
              </div>
              <div>
                <Link
                  to="/auth"
                  className="inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-lg hover:bg-light-surface-container-lowest transition-colors duration-state-change"
                >
                  <span>Become a Partner</span>
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
