from django.db import transaction, IntegrityError
from django.db.models import Sum, Case, When, F, BigIntegerField
from merchants.models import Merchant, LedgerEntry
from .models import PayoutRequest

class InsufficientFundsError(Exception):
    pass

LEGAL_TRANSITIONS = {
    'pending': ['processing'],
    'processing': ['completed', 'failed'],
    'completed': [],
    'failed': []
}

def get_available_balance(merchant):
    result = LedgerEntry.objects.filter(merchant=merchant).aggregate(
        balance=Sum(
            Case(
                When(entry_type='credit', then=F('amount_paise')),
                When(entry_type='debit', then=-F('amount_paise')),
                output_field=BigIntegerField()
            )
        )
    )
    return result['balance'] or 0

def get_held_balance(merchant):
    result = PayoutRequest.objects.filter(
        merchant=merchant,
        status__in=['pending', 'processing']
    ).aggregate(
        held=Sum('amount_paise')
    )
    return result['held'] or 0

def validate_transition(current_status, new_status):
    allowed = LEGAL_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise ValueError(f"Illegal transition from {current_status} to {new_status}")

def transition_payout_status(payout, new_status):
    validate_transition(payout.status, new_status)
    payout.status = new_status
    payout.save(update_fields=['status', 'updated_at'])

@transaction.atomic
def create_payout(merchant, amount_paise, bank_account, idempotency_key_str):
    # Step 1: Lock merchant row
    locked_merchant = Merchant.objects.select_for_update().get(id=merchant.id)
    
    # Step 2: Calculate available balance inside the lock
    balance = get_available_balance(locked_merchant)
    
    # Step 3: Check balance
    if balance < amount_paise:
        raise InsufficientFundsError(
            f"Insufficient balance. Available: {balance} paise, Requested: {amount_paise} paise"
        )
        
    # Step 4: Create PayoutRequest
    payout = PayoutRequest.objects.create(
        merchant=locked_merchant,
        bank_account=bank_account,
        amount_paise=amount_paise,
        status='pending'
    )
    
    # Step 5: Create LedgerEntry
    LedgerEntry.objects.create(
        merchant=locked_merchant,
        entry_type='debit',
        amount_paise=amount_paise,
        description=f"Payout hold #{payout.id}",
        payout=payout
    )
    
    # Step 6: Return payout
    return payout

@transaction.atomic
def mark_payout_failed(payout_id):
    # Step 1: Get payout using select_for_update
    payout = PayoutRequest.objects.select_for_update().get(id=payout_id)
    
    # Step 2: Call transition_payout_status
    transition_payout_status(payout, 'failed')
    
    # Step 3: Create LedgerEntry refund
    LedgerEntry.objects.create(
        merchant=payout.merchant,
        entry_type='credit',
        amount_paise=payout.amount_paise,
        description=f"Payout refund #{payout.id}",
        payout=payout
    )
    
    # Step 4: Return payout
    return payout
