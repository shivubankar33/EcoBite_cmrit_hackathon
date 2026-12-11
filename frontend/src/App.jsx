import { BrowserRouter, Route, Routes } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import AuthPage from './pages/AuthPage';
import ConsumerHomeMapPage from './pages/ConsumerHomeMapPage';
import ProducerAddFoodPage from './pages/ProducerAddFoodPage';
import ProducerPickupAnalyticsDashboard from './dashboards/ProducerPickupAnalyticsDashboard';
import AdminDashboard from './dashboards/AdminDashboard';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/explore" element={<ConsumerHomeMapPage />} />
        <Route path="/producer/add-food" element={<ProducerAddFoodPage />} />
        <Route path="/producer/dashboard" element={<ProducerPickupAnalyticsDashboard />} />
        <Route path="/admin/dashboard" element={<AdminDashboard />} />
      </Routes>
    </BrowserRouter>
  );
}
