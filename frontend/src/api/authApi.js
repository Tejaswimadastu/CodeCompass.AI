import axiosClient from './axiosClient';

export const authApi = {
  register: async (name, email, password) => {
    const response = await axiosClient.post('/auth/register', { name, email, password });
    return response.data;
  },
  
  login: async (email, password) => {
    const response = await axiosClient.post('/auth/login', { email, password });
    return response.data;
  },

  getMe: async () => {
    const response = await axiosClient.get('/auth/me');
    return response.data;
  }
};
