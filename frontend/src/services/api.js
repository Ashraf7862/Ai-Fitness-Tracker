import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8001/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`; // Let Axios handle capitalization
  }
  return config;
});

export default api;
