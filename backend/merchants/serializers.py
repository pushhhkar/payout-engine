from rest_framework import serializers
from django.db.models import Sum, Case, When, F, BigIntegerField
from .models import Merchant, BankAccount, LedgerEntry
from payouts.models import PayoutRequest

class MerchantSerializer(serializers.ModelSerializer):
    available_balance_paise = serializers.SerializerMethodField()
    held_balance_paise = serializers.SerializerMethodField()

    class Meta:
        model = Merchant
        fields = ['id', 'name', 'email', 'created_at', 'available_balance_paise', 'held_balance_paise']

    def get_available_balance_paise(self, obj):
        result = LedgerEntry.objects.filter(merchant=obj).aggregate(
            balance=Sum(
                Case(
                    When(entry_type='credit', then=F('amount_paise')),
                    When(entry_type='debit', then=-F('amount_paise')),
                    output_field=BigIntegerField()
                )
            )
        )
        return result['balance'] or 0

    def get_held_balance_paise(self, obj):
        result = PayoutRequest.objects.filter(
            merchant=obj, 
            status__in=['pending', 'processing']
        ).aggregate(held=Sum('amount_paise'))
        return result['held'] or 0

class BankAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankAccount
        fields = ['id', 'merchant', 'account_number', 'ifsc_code', 'account_holder_name', 'is_default', 'created_at']

class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = ['id', 'merchant', 'entry_type', 'amount_paise', 'description', 'payout', 'created_at']
