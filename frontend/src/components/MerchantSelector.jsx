const MerchantSelector = ({ selectedMerchantId, onSelect }) => {
  const merchants = [
    { id: 1, name: 'Rajesh Design Studio' },
    { id: 2, name: 'Priya Freelance Dev' },
    { id: 3, name: 'Kumar Digital Agency' }
  ];
  return (
    <div className="w-full">
      <label htmlFor="merchant" className="block text-sm font-medium text-slate-400 mb-1">
        Active Merchant
      </label>
      <select
        id="merchant"
        value={selectedMerchantId}
        onChange={(e) => onSelect(parseInt(e.target.value))}
        className="block w-full rounded-md border-0 py-2 pl-3 pr-10 text-gray-900 ring-1 ring-inset ring-gray-300 focus:ring-2 focus:ring-indigo-600 sm:text-sm sm:leading-6 bg-white"
      >
        {merchants.map((merchant) => (
          <option key={merchant.id} value={merchant.id}>
            {merchant.name} (ID: {merchant.id})
          </option>
        ))}
      </select>
    </div>
  );
};
export default MerchantSelector;
