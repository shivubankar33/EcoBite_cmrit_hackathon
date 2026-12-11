import api from './api';

export async function registerConsumer(payload) {
  const response = await api.post('/auth/register/consumer', payload);
  return response.data;
}

export async function registerProducer(payload) {
  const response = await api.post('/auth/register/producer', payload);
  return response.data;
}

export async function loginUser(payload) {
  const response = await api.post('/auth/login', payload);
  return response.data;
}

export async function logoutUser() {
  const response = await api.post('/auth/logout');
  return response.data;
}

export async function fetchCurrentUser() {
  const response = await api.get('/auth/me');
  return response.data;
}

export async function updateUserProfile(payload) {
  const response = await api.patch('/auth/me', payload);
  return response.data;
}

export async function changeUserPassword(payload) {
  const response = await api.post('/auth/change-password', payload);
  return response.data;
}

export async function requestPasswordReset(email) {
  const response = await api.post('/auth/forgot-password', { email });
  return response.data;
}

export async function confirmPasswordReset(payload) {
  const response = await api.post('/auth/reset-password', payload);
  return response.data;
}

export async function fetchConsumerDashboard() {
  const response = await api.get('/consumer/dashboard');
  return response.data;
}

export async function fetchProducerDashboard() {
  const response = await api.get('/producer/dashboard');
  return response.data;
}

export async function fetchAdminDashboard() {
  const response = await api.get('/admin/dashboard');
  return response.data;
}

export async function createAdminAccount(payload) {
  const response = await api.post('/admin/users', payload);
  return response.data;
}

export async function updateProducerVerification(producerId, verificationStatus) {
  const response = await api.patch(`/admin/producers/${producerId}/verification`, {
    verification_status: verificationStatus,
  });
  return response.data;
}
