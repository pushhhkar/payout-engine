from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from .models import LedgerEntry
from .serializers import MerchantSerializer, LedgerEntrySerializer
from payouts.views import get_merchant_from_request

class MerchantDetailView(APIView):
    def get(self, request, merchant_id):
        merchant = get_merchant_from_request(request)
        if not merchant or merchant.id != merchant_id:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
            
        serializer = MerchantSerializer(merchant)
        return Response(serializer.data)

class MerchantLedgerPagination(PageNumberPagination):
    page_size = 20

class MerchantLedgerView(APIView):
    def get(self, request, merchant_id):
        merchant = get_merchant_from_request(request)
        if not merchant or merchant.id != merchant_id:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
            
        entries = LedgerEntry.objects.filter(merchant=merchant).order_by('-created_at')
        
        paginator = MerchantLedgerPagination()
        paginated_entries = paginator.paginate_queryset(entries, request)
        serializer = LedgerEntrySerializer(paginated_entries, many=True)
        return paginator.get_paginated_response(serializer.data)
