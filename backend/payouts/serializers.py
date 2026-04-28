from rest_framework import serializers
from .models import PayoutRequest
from merchants.models import BankAccount

class PayoutRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayoutRequest
        fields = ['id', 'merchant', 'bank_account', 'amount_paise', 'status', 'attempt_count', 'failure_reason', 'created_at', 'updated_at']
        read_only_fields = ['id', 'merchant', 'status', 'attempt_count', 'failure_reason', 'created_at', 'updated_at']

    def validate_amount_paise(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        if not isinstance(value, int):
            raise serializers.ValidationError("Amount must be a whole number")
        return value

class PayoutRequestCreateSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1)
    bank_account_id = serializers.IntegerField()

    def validate_amount_paise(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value

    def validate(self, data):
        merchant = self.context.get('merchant')
        if not merchant:
            raise serializers.ValidationError("Merchant context is missing.")
            
        if not BankAccount.objects.filter(id=data['bank_account_id'], merchant=merchant).exists():
            raise serializers.ValidationError({"bank_account_id": "Bank account does not belong to this merchant."})
            
        return data
