import api from './api';

export async function fetchAdminUsers(params = {}) {
  const response = await api.get('/admin/users', { params });
  return response.data;
}

export async function updateAdminUserStatus(userId, isActive) {
  const response = await api.patch(`/admin/users/${userId}/status`, { is_active: isActive });
  return response.data;
}

export async function fetchAdminProducers(params = {}) {
  const response = await api.get('/admin/producers', { params });
  return response.data;
}

export async function fetchAdminProducerListings(producerId, params = {}) {
  const response = await api.get(`/admin/producers/${producerId}/listings`, { params });
  return response.data;
}

export async function fetchAdminListings(params = {}) {
  const response = await api.get('/admin/listings', { params });
  return response.data;
}

export async function removeAdminListing(listingId) {
  const response = await api.post(`/admin/listings/${listingId}/remove`);
  return response.data;
}

export async function fetchAdminReports(params = {}) {
  const response = await api.get('/admin/reports', { params });
  return response.data;
}

export async function moderateAdminReport(reportId, payload) {
  const response = await api.patch(`/admin/reports/${reportId}`, payload);
  return response.data;
}

export async function fetchAdminReservations(params = {}) {
  const response = await api.get('/admin/reservations', { params });
  return response.data;
}

export async function fetchAdminNgos(params = {}) {
  const response = await api.get('/admin/ngos', { params });
  return response.data;
}

export async function createAdminNgo(payload) {
  const response = await api.post('/admin/ngos', payload);
  return response.data;
}

export async function updateAdminNgo(ngoId, payload) {
  const response = await api.patch(`/admin/ngos/${ngoId}`, payload);
  return response.data;
}

export async function updateAdminNgoVerification(ngoId, verificationStatus) {
  const response = await api.patch(`/admin/ngos/${ngoId}/verification`, {
    verification_status: verificationStatus,
  });
  return response.data;
}

export async function fetchAdminAuditLogs(limit = 50) {
  const response = await api.get('/admin/audit-logs', { params: { limit } });
  return response.data;
}
