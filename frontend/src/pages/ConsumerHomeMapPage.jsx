import PlaceholderPage from '../components/PlaceholderPage';

export default function ConsumerHomeMapPage() {
  return (
    <PlaceholderPage
      badge="Stitch Route: ConsumerHomeMap"
      title="Consumer Discovery & Nearby Map"
      description="Hyperlocal food rescue discovery combining Google Maps Platform proximity views, live box counts, and QR pickup reservations."
      plannedModules={[
        'Google Maps Platform store pins and walking distance calculation',
        'Category, pickup window, and dietary filtering',
        'Razorpay test-mode reservation checkout and QR pickup ticket issuance',
      ]}
    />
  );
}
