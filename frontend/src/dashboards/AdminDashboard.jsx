import PlaceholderPage from '../components/PlaceholderPage';

export default function AdminDashboard() {
  return (
    <PlaceholderPage
      badge="Stitch Route: AdminDashboard"
      title="Admin & NGO Sustainability Analytics"
      description="Platform oversight dashboard for verifying food partners, auditing emission-factor calculations, and monitoring neighborhood impact."
      plannedModules={[
        'Partner verification and compliance approval queue',
        'Aggregated meals rescued and CO₂e emission-factor reporting',
        'NGO and community surplus distribution metrics',
      ]}
    />
  );
}
