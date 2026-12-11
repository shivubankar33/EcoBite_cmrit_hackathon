import api from './api';

export async function fetchBackendHealth() {
  const response = await api.get('/health');
  return response.data;
}
