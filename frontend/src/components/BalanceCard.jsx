const formatCurrency = (paise) => {
  const rupees = paise / 100;
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR'
  }).format(rupees);
};
const BalanceCard = ({ availableBalance, heldBalance, onRefresh }) => {
  return (
    <div className="bg-white overflow-hidden rounded-lg shadow">
      <div className="p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg leading-6 font-medium text-gray-900">Account Balance</h3>
          <button
            onClick={onRefresh}
            className="text-sm text-indigo-600 hover:text-indigo-900 font-medium"
          >
            Refresh
          </button>
        </div>
        <div className="mb-4">
          <p className="text-sm font-medium text-gray-500 truncate mb-1">Available to Payout</p>
          <div className="text-3xl font-bold text-gray-900">
            {availableBalance !== undefined ? formatCurrency(availableBalance) : '₹0.00'}
          </div>
        </div>
        <div className="flex items-center text-sm">
          <svg className="flex-shrink-0 mr-1.5 h-4 w-4 text-gray-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z" clipRule="evenodd" />
          </svg>
          <span className="text-gray-500 font-medium">Held Balance: </span>
          <span className="ml-1 text-gray-900">
            {heldBalance !== undefined ? formatCurrency(heldBalance) : '₹0.00'}
          </span>
        </div>
      </div>
    </div>
  );
};
export default BalanceCard;
