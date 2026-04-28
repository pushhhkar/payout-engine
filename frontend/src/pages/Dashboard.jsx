import { useState, useEffect } from 'react';
import apiClient, { getHeaders } from '../api/client';
import MerchantSelector from '../components/MerchantSelector';
import BalanceCard from '../components/BalanceCard';
import PayoutForm from '../components/PayoutForm';
import PayoutTable from '../components/PayoutTable';
import LedgerTable from '../components/LedgerTable';
const Dashboard = () => {
  const [merchantId, setMerchantId] = useState(1);
  const [merchantData, setMerchantData] = useState(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [bankAccountId, setBankAccountId] = useState(1);
  const fetchMerchantData = async () => {
    try {
      const response = await apiClient.get(`/api/v1/merchants/${merchantId}/`, {
        headers: getHeaders(merchantId)
      });
      setMerchantData(response.data);
    } catch (error) {
      console.error('Failed to fetch merchant data:', error);
    }
  };
  useEffect(() => {
    fetchMerchantData();
  }, [merchantId, refreshTrigger]);
  const handleRefresh = () => {
    setRefreshTrigger(prev => prev + 1);
  };
  return (
    <div className="min-h-screen flex bg-slate-50">
      <div className="w-64 bg-slate-900 text-white flex flex-col flex-shrink-0 shadow-lg">
        <div className="p-6">
          <h1 className="text-2xl font-bold tracking-tight text-white mb-1">Playto</h1>
          <p className="text-slate-400 text-sm font-medium mb-8">Payout Engine</p>
          <div className="pt-4 border-t border-slate-700">
            <MerchantSelector
              selectedMerchantId={merchantId}
              onSelect={(id) => {
                setMerchantId(id);
                setBankAccountId(id);
              }}
            />
          </div>
        </div>
        {merchantData && (
          <div className="mt-auto p-6 bg-slate-800">
            <p className="text-xs text-slate-400 uppercase tracking-wider font-semibold mb-1">Merchant Details</p>
            <p className="text-sm font-medium text-white truncate">{merchantData.name}</p>
            <p className="text-xs text-slate-400 truncate mt-1">{merchantData.email}</p>
          </div>
        )}
      </div>
      <div className="flex-1 overflow-auto">
        <div className="max-w-7xl mx-auto p-8 space-y-6">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <BalanceCard
              availableBalance={merchantData?.available_balance_paise}
              heldBalance={merchantData?.held_balance_paise}
              onRefresh={handleRefresh}
            />
            <PayoutForm
              merchantId={merchantId}
              bankAccountId={bankAccountId}
              onSuccess={handleRefresh}
            />
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[600px]">
            <div className="lg:col-span-2 h-full">
              <PayoutTable
                merchantId={merchantId}
                refreshTrigger={refreshTrigger}
              />
            </div>
            <div className="h-full">
              <LedgerTable
                merchantId={merchantId}
                refreshTrigger={refreshTrigger}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
export default Dashboard;
