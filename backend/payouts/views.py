from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from merchants.models import Merchant, BankAccount
from .models import PayoutRequest, IdempotencyKey
from .serializers import PayoutRequestSerializer, PayoutRequestCreateSerializer
from .services import create_payout, InsufficientFundsError
from .tasks import process_payout

def get_merchant_from_request(request):
    merchant_id = request.headers.get('X-Merchant-ID')
    if not merchant_id:
        return None
    try:
        return Merchant.objects.get(id=merchant_id)
    except (Merchant.DoesNotExist, ValueError):
        return None

class PayoutListCreateView(APIView):
    def post(self, request):
        idempotency_key = request.headers.get('Idempotency-Key')
        if not idempotency_key:
            return Response({"detail": "Idempotency-Key header is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        merchant = get_merchant_from_request(request)
        if not merchant:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
            
        # Check if IdempotencyKey exists
        try:
            idem_obj = IdempotencyKey.objects.get(key=idempotency_key, merchant=merchant)
            return Response(idem_obj.response_body, status=idem_obj.response_status)
        except IdempotencyKey.DoesNotExist:
            pass
            
        serializer = PayoutRequestCreateSerializer(data=request.data, context={'merchant': merchant})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        amount_paise = serializer.validated_data['amount_paise']
        bank_account_id = serializer.validated_data['bank_account_id']
        bank_account = BankAccount.objects.get(id=bank_account_id, merchant=merchant)
        
        try:
            payout = create_payout(merchant, amount_paise, bank_account, idempotency_key)
            result_serializer = PayoutRequestSerializer(payout)
            response_body = result_serializer.data
            
            IdempotencyKey.objects.create(
                key=idempotency_key,
                merchant=merchant,
                response_body=response_body,
                response_status=status.HTTP_201_CREATED,
                payout=payout
            )
            
            process_payout.delay(payout.id)
            
            return Response(response_body, status=status.HTTP_201_CREATED)
            
        except InsufficientFundsError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except IntegrityError:
            # Another request created the key simultaneously
            idem_obj = IdempotencyKey.objects.get(key=idempotency_key, merchant=merchant)
            return Response(idem_obj.response_body, status=idem_obj.response_status)

    def get(self, request):
        merchant = get_merchant_from_request(request)
        if not merchant:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
            
        payouts = PayoutRequest.objects.filter(merchant=merchant).order_by('-created_at')
        serializer = PayoutRequestSerializer(payouts, many=True)
        return Response(serializer.data)

class PayoutDetailView(APIView):
    def get(self, request, payout_id):
        merchant = get_merchant_from_request(request)
        if not merchant:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)
            
        payout = get_object_or_404(PayoutRequest, id=payout_id, merchant=merchant)
        serializer = PayoutRequestSerializer(payout)
        return Response(serializer.data)
