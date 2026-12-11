import PlaceholderPage from '../components/PlaceholderPage';

export default function AuthPage() {
  return (
    <PlaceholderPage
      badge="Stitch Route: EcoBiteAuth"
      title="Sign In & Partner Onboarding"
      description="Authentication portal for consumers and local food businesses (bakeries, cafés, restaurants, and grocers)."
      plannedModules={[
        'Consumer and Partner sign-in / registration',
        'Role-based access routing (Consumer, Producer, Admin/NGO)',
        'Partner business verification metadata',
      ]}
    />
  );
}
