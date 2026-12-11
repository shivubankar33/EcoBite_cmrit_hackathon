import api from './api';

export const FOOD_CATEGORIES = [
  { value: 'bakery', label: 'Bakery products' },
  { value: 'fruits', label: 'Fruits' },
  { value: 'vegetables', label: 'Vegetables' },
  { value: 'cooked_meals', label: 'Cooked meals' },
  { value: 'dairy', label: 'Dairy products' },
  { value: 'grocery', label: 'Grocery products' },
  { value: 'other', label: 'Other surplus food' },
];

export const QUANTITY_UNITS = ['box', 'kg', 'pack', 'portion', 'litre', 'tray', 'item'];

export async function fetchCarbonFactors() {
  const response = await api.get('/carbon/factors');
  return response.data;
}

export async function uploadFoodImage(file) {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/producer/uploads/image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

export async function analyzeFoodImage(file) {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/ai/analyze-food', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 30000,
  });
  return response.data;
}

export async function fetchProducerOverview() {
  const response = await api.get('/producer/overview');
  return response.data;
}

export async function fetchProducerListings(statusFilter = 'all') {
  const response = await api.get('/producer/listings', {
    params: { status_filter: statusFilter },
  });
  return response.data;
}

export async function createFoodListing(payload) {
  const response = await api.post('/producer/listings', payload);
  return response.data;
}

export async function createAIDraftListing(payload) {
  const response = await api.post('/producer/listings/ai-draft', payload);
  return response.data;
}

export async function updateFoodListing(listingId, payload) {
  const response = await api.patch(`/producer/listings/${listingId}`, payload);
  return response.data;
}

export async function approveDraftListing(listingId) {
  const response = await api.post(`/producer/listings/${listingId}/approve`);
  return response.data;
}

export async function deleteFoodListing(listingId) {
  const response = await api.delete(`/producer/listings/${listingId}`);
  return response.data;
}

export async function fetchProducerReservations(statusFilter = 'all') {
  const response = await api.get('/producer/reservations', {
    params: { status_filter: statusFilter },
  });
  return response.data;
}

export async function verifyPickupCode(payload) {
  const response = await api.post('/producer/pickup/verify', payload);
  return response.data;
}

export async function verifyScannedPickupToken(token) {
  const configuredBase =
    import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';
  const apiOrigin = new URL(configuredBase, window.location.origin).origin;
  const response = await api.post(`${apiOrigin}/api/pickup/verify`, { token });
  return response.data;
}

export async function fetchProducerAnalytics() {
  const response = await api.get('/producer/analytics');
  return response.data;
}

export async function fetchProducerNotifications() {
  const response = await api.get('/producer/notifications');
  return response.data;
}

export async function markNotificationRead(notificationId) {
  const response = await api.patch(`/producer/notifications/${notificationId}/read`);
  return response.data;
}

export async function markAllNotificationsRead() {
  const response = await api.post('/producer/notifications/read-all');
  return response.data;
}
