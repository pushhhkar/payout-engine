from django.contrib import admin
from .models import PayoutRequest, IdempotencyKey

@admin.register(PayoutRequest)
class PayoutRequestAdmin(admin.ModelAdmin):
    list_display = ('merchant', 'amount_paise', 'status', 'attempt_count', 'created_at', 'updated_at')

@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(admin.ModelAdmin):
    list_display = ('key', 'merchant', 'response_status', 'created_at')
