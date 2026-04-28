import { useState } from 'react';
import apiClient, { getHeaders } from '../api/client';
function generateUUID() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    var r = Math.random() * 16 | 0, v = c == 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
}
const PayoutForm = ({ merchantId, bankAccountId, onSuccess }) => {
  const [amountRupees, setAmountRupees] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setLoading(true);
    if (!amountRupees || isNaN(amountRupees) || Number(amountRupees) <= 0) {
      setError('Please enter a valid amount.');
      setLoading(false);
      return;
    }
    const amountPaise = Math.round(Number(amountRupees) * 100);
    const idempotencyKey = generateUUID();
    try {
      await apiClient.post('/api/v1/payouts/', {
        amount_paise: amountPaise,
        bank_account_id: bankAccountId
      }, {
        headers: {
          ...getHeaders(merchantId),
          'Idempotency-Key': idempotencyKey
        }
      });
      setSuccessMsg('Payout requested successfully!');
      setAmountRupees('');
      if (onSuccess) onSuccess();
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.error || 'Failed to request payout.');
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="bg-white shadow rounded-lg p-5">
      <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Request Payout</h3>
      {error && (
        <div className="mb-4 bg-red-50 p-3 rounded-md border border-red-200">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      )}
      {successMsg && (
        <div className="mb-4 bg-green-50 p-3 rounded-md border border-green-200">
          <p className="text-sm text-green-600">{successMsg}</p>
        </div>
      )}
      <form onSubmit={handleSubmit}>
        <div className="mb-4">
          <label htmlFor="amount" className="block text-sm font-medium text-gray-700">
            Amount (₹)
          </label>
          <div className="mt-1 relative rounded-md shadow-sm">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <span className="text-gray-500 sm:text-sm">₹</span>
            </div>
            <input
              type="number"
              name="amount"
              id="amount"
              step="0.01"
              min="0.01"
              className="focus:ring-indigo-500 focus:border-indigo-500 block w-full pl-7 pr-12 sm:text-sm border-gray-300 rounded-md py-2 border"
              placeholder="0.00"
              value={amountRupees}
              onChange={(e) => setAmountRupees(e.target.value)}
              disabled={loading}
              required
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={loading || !bankAccountId}
          className={`w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white ${
            loading || !bankAccountId ? 'bg-indigo-400 cursor-not-allowed' : 'bg-indigo-600 hover:bg-indigo-700'
          } focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500`}
        >
          {loading ? 'Processing...' : 'Request Payout'}
        </button>
      </form>
    </div>
  );
};
export default PayoutForm;
