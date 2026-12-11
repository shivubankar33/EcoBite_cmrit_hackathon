import PlaceholderPage from '../components/PlaceholderPage';

export default function ProducerAddFoodPage() {
  return (
    <PlaceholderPage
      badge="Stitch Route: ProducerAddFood"
      title="AI-Assisted Food Listing Workflow"
      description="Upload surplus food photos for OpenCV + YOLO item detection and draft creation, with mandatory producer review before publishing."
      plannedModules={[
        'Surplus image upload to FastAPI AI detection endpoint',
        'Human-in-the-loop review and food safety confirmation',
        'Carbon emission factor estimation and dynamic discount recommendations',
      ]}
    />
  );
}
