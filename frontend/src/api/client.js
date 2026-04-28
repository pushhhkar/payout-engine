import axios from 'axios';
const apiClient = axios.create({
  baseURL: '',
});
export const getHeaders = (merchantId) => {
  return {
    'X-Merchant-ID': merchantId,
    'Content-Type': 'application/json'
  };
};
export default apiClient;
