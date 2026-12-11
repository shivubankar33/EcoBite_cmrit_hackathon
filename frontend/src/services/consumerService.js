import api from './api';

export async function fetchConsumerHome(params = {}) {
  const response = await api.get('/consumer/home', { params });
  return response.data;
}

export async function fetchConsumerListings(params = {}) {
  const response = await api.get('/consumer/listings', { params });
  return response.data;
}

export async function fetchConsumerCategories() {
  const response = await api.get('/consumer/categories');
  return response.data;
}

export async function fetchConsumerListingDetail(listingId, params = {}) {
  const response = await api.get(`/consumer/listings/${listingId}`, { params });
  return response.data;
}

export async function reportConsumerListing(listingId, reason) {
  const response = await api.post(`/consumer/listings/${listingId}/report`, { reason });
  return response.data;
}

export async function createConsumerReservation(payload) {
  const response = await api.post('/consumer/reservations', payload);
  return response.data;
}

export async function fetchConsumerOrders(statusFilter = 'all') {
  const response = await api.get('/consumer/reservations', {
    params: { status_filter: statusFilter },
  });
  return response.data;
}

export async function cancelConsumerReservation(reservationId) {
  const response = await api.post(`/consumer/reservations/${reservationId}/cancel`);
  return response.data;
}

export async function fetchConsumerTicket(reservationId) {
  const response = await api.post(`/consumer/tickets/${reservationId}/issue`);
  return response.data;
}

export async function fetchConsumerFavourites() {
  const response = await api.get('/consumer/favourites');
  return response.data;
}

export async function toggleConsumerFavourite(producerId) {
  const response = await api.post(`/consumer/favourites/${producerId}`);
  return response.data;
}

export async function fetchConsumerCarbonImpact() {
  const response = await api.get('/consumer/carbon-impact');
  return response.data;
}

export async function fetchNearbyProducers({ lat, lng, radiusKm = 10 }) {
  const configuredBase = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';
  const apiOrigin =
    configuredBase.startsWith('http://') || configuredBase.startsWith('https://')
      ? new URL(configuredBase).origin
      : window.location.origin;
  const response = await api.get(`${apiOrigin}/api/maps/producers/nearby`, {
    params: { lat, lng, radius_km: radiusKm },
  });
  return response.data;
}

function getApiOrigin() {
  const configuredBase = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';
  return configuredBase.startsWith('http://') || configuredBase.startsWith('https://')
    ? new URL(configuredBase).origin
    : window.location.origin;
}

export async function suggestRescueRecipes(payload) {
  const response = await api.post(`${getApiOrigin()}/api/recipes/suggest`, payload);
  return response.data;
}

export async function fetchSavedRecipes() {
  const response = await api.get(`${getApiOrigin()}/api/recipes/saved`);
  return response.data;
}

export async function saveRescueRecipe(recipe) {
  const response = await api.post(`${getApiOrigin()}/api/recipes/saved`, { recipe });
  return response.data;
}

export async function deleteSavedRecipe(recipeId) {
  const response = await api.delete(`${getApiOrigin()}/api/recipes/saved/${recipeId}`);
  return response.data;
}
