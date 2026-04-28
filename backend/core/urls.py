from django.contrib import admin
from django.urls import path
from merchants.views import MerchantDetailView, MerchantLedgerView
from payouts.views import PayoutListCreateView, PayoutDetailView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/merchants/<int:merchant_id>/', MerchantDetailView.as_view(), name='merchant-detail'),
    path('api/v1/merchants/<int:merchant_id>/ledger/', MerchantLedgerView.as_view(), name='merchant-ledger'),
    path('api/v1/payouts/', PayoutListCreateView.as_view(), name='payout-list-create'),
    path('api/v1/payouts/<int:payout_id>/', PayoutDetailView.as_view(), name='payout-detail'),
]
