from django.contrib import admin
from .models import Merchant, BankAccount, LedgerEntry

@admin.register(Merchant)
class MerchantAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'created_at')

@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('merchant', 'account_number', 'ifsc_code', 'is_default')

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ('merchant', 'entry_type', 'amount_paise', 'description', 'created_at')
