import { useState, useEffect } from 'react';
import apiClient, { getHeaders } from '../api/client';
import StatusBadge from './StatusBadge';
const PayoutTable = ({ merchantId, refreshTrigger }) => {
  const [payouts, setPayouts] = useState([]);
  const [loading, setLoading] = useState(true);
  const fetchPayouts = async () => {
    try {
      const response = await apiClient.get('/api/v1/payouts/', {
        headers: getHeaders(merchantId)
      });
      const data = response.data.results ? response.data.results : response.data;
      setPayouts(data);
    } catch (error) {
      console.error('Failed to fetch payouts:', error);
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    setLoading(true);
    fetchPayouts();
    const interval = setInterval(() => {
      fetchPayouts();
    }, 5000);
    return () => clearInterval(interval);
  }, [merchantId, refreshTrigger]);
  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    const day = String(date.getDate()).padStart(2, '0');
    const month = date.toLocaleString('default', { month: 'short' });
    const year = date.getFullYear();
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${day} ${month} ${year} ${hours}:${minutes}`;
  };
  return (
    <div className="bg-white shadow rounded-lg overflow-hidden flex flex-col h-full">
      <div className="px-5 py-4 border-b border-gray-200">
        <h3 className="text-lg leading-6 font-medium text-gray-900">Recent Payouts</h3>
      </div>
      <div className="flex-1 overflow-auto">
        {loading && payouts.length === 0 ? (
          <div className="p-5 text-center text-gray-500 text-sm">Loading payouts...</div>
        ) : payouts.length === 0 ? (
          <div className="p-5 text-center text-gray-500 text-sm">No payouts found.</div>
        ) : (
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">ID</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Amount</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Updated At</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {payouts.map((payout) => (
                <tr key={payout.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">#{payout.id}</td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    ₹{(payout.amount_paise / 100).toFixed(2)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <StatusBadge status={payout.status} />
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {formatDate(payout.updated_at || payout.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
export default PayoutTable;
