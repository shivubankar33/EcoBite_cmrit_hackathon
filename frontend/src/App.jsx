import { BrowserRouter, Route, Routes } from 'react-router-dom';
import PlaceholderPage from './components/PlaceholderPage';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import AdminDashboard from './dashboards/AdminDashboard';
import ProducerPickupAnalyticsDashboard from './dashboards/ProducerPickupAnalyticsDashboard';
import AuthPage from './pages/AuthPage';
import ConsumerHomeMapPage from './pages/ConsumerHomeMapPage';
import ConsumerCarbonSavingsPage from './pages/consumer/ConsumerCarbonSavingsPage';
import ConsumerCategoriesPage from './pages/consumer/ConsumerCategoriesPage';
import ConsumerFavouritesPage from './pages/consumer/ConsumerFavouritesPage';
import ConsumerFoodDetailPage from './pages/consumer/ConsumerFoodDetailPage';
import ConsumerNearbyPage from './pages/consumer/ConsumerNearbyPage';
import ConsumerOrdersPage from './pages/consumer/ConsumerOrdersPage';
import ConsumerPickupTicketPage from './pages/consumer/ConsumerPickupTicketPage';
import ConsumerRecipesPage from './pages/consumer/ConsumerRecipesPage';
import LandingPage from './pages/LandingPage';
import ProducerAddFoodPage from './pages/ProducerAddFoodPage';
import ProducerPickupScanPage from './pages/ProducerPickupScanPage';
import ProfilePage from './pages/ProfilePage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter
        future={{
          v7_startTransition: true,
          v7_relativeSplatPath: true,
        }}
      >
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/login" element={<AuthPage initialMode="login" />} />
          <Route path="/register" element={<AuthPage initialMode="register" />} />

          <Route
            path="/profile"
            element={
              <ProtectedRoute allowedRoles={['consumer', 'producer', 'admin']}>
                <ProfilePage />
              </ProtectedRoute>
            }
          />

          {/* Consumer Marketplace Routes */}
          <Route
            path="/explore"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerHomeMapPage mode="explore" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/explore"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerHomeMapPage mode="explore" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/home"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerHomeMapPage mode="home" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/dashboard"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerHomeMapPage mode="home" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/categories"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerCategoriesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/nearby"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerNearbyPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/food/:listingId"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerFoodDetailPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/reservations"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerOrdersPage mode="reservations" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/orders"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerOrdersPage mode="orders" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/favourites"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerFavouritesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/tickets"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerPickupTicketPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/tickets/:reservationId"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerPickupTicketPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/carbon"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerCarbonSavingsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/consumer/recipes"
            element={
              <ProtectedRoute allowedRoles={['consumer']}>
                <ConsumerRecipesPage />
              </ProtectedRoute>
            }
          />

          {/* Producer Routes */}
          <Route
            path="/producer/add-food"
            element={
              <ProtectedRoute allowedRoles={['producer']}>
                <ProducerAddFoodPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/producer/dashboard"
            element={
              <ProtectedRoute allowedRoles={['producer']}>
                <ProducerPickupAnalyticsDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/producer/scan"
            element={
              <ProtectedRoute allowedRoles={['producer']}>
                <ProducerPickupScanPage />
              </ProtectedRoute>
            }
          />

          {/* Admin Routes */}
          <Route path="/admin/login" element={<AuthPage initialMode="admin-login" />} />
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/dashboard"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminDashboard />
              </ProtectedRoute>
            }
          />

          <Route
            path="*"
            element={
              <PlaceholderPage
                badge="404 · Page Not Found"
                title="We couldn't find that page"
                description="The route you requested does not exist or may have moved."
              />
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
