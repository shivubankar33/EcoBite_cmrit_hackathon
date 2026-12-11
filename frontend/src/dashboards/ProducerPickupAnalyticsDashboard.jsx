import PlaceholderPage from '../components/PlaceholderPage';

export default function ProducerPickupAnalyticsDashboard() {
  return (
    <PlaceholderPage
      badge="Stitch Route: ProducerPickupAnalytics"
      title="Producer Portal & QR Pickup Analytics"
      description="Partner operations console for scanning/verifying consumer QR pickup tickets and tracking recovered revenue and CO₂e avoided."
      plannedModules={[
        'QR pickup ticket scanner and cryptographic verification',
        'Active and completed surplus deal management',
        'Recovered revenue and CO₂e diversion analytics',
      ]}
    />
  );
}
