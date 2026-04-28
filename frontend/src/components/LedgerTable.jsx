import { useState, useEffect } from 'react';
import apiClient, { getHeaders } from '../api/client';
const LedgerTable = ({ merchantId, refreshTrigger }) => {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const fetchLedger = async () => {
    try {
      const response = await apiClient.get(`/api/v1/merchants/${merchantId}/ledger/`, {
        headers: getHeaders(merchantId)
      });
      const data = response.data.results ? response.data.results : response.data;
      setEntries(data.slice(0, 10));
    } catch (error) {
      console.error('Failed to fetch ledger:', error);
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    setLoading(true);
    fetchLedger();
    const interval = setInterval(() => {
      fetchLedger();
    }, 10000);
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
        <h3 className="text-lg leading-6 font-medium text-gray-900">Ledger</h3>
      </div>
      <div className="flex-1 overflow-auto p-5">
        {loading && entries.length === 0 ? (
          <div className="text-center text-gray-500 text-sm">Loading ledger...</div>
        ) : entries.length === 0 ? (
          <div className="text-center text-gray-500 text-sm">No ledger entries found.</div>
        ) : (
          <div className="space-y-3">
            {entries.map((entry) => {
              const isCredit = entry.entry_type.toUpperCase() === 'CREDIT';
              return (
                <div
                  key={entry.id}
                  className={`p-3 bg-gray-50 rounded border-l-4 ${isCredit ? 'border-l-green-500' : 'border-l-red-500'}`}
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className={`text-xs font-bold px-2 py-0.5 rounded-sm ${isCredit ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                      {entry.entry_type.toUpperCase()}
                    </span>
                    <span className={`font-semibold ${isCredit ? 'text-green-600' : 'text-red-600'}`}>
                      {isCredit ? '+' : '-'}₹{(entry.amount_paise / 100).toFixed(2)}
                    </span>
                  </div>
                  <p className="text-sm text-gray-700 mt-1">{entry.description}</p>
                  <p className="text-xs text-gray-400 mt-2">{formatDate(entry.created_at)}</p>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
export default LedgerTable;
