# payouts/tests/test_concurrency.py

import threading
from django.test import TestCase, TransactionTestCase
from merchants.models import Merchant, BankAccount, LedgerEntry
from payouts.models import PayoutRequest
from payouts.services import create_payout, get_available_balance, InsufficientFundsError

class ConcurrentPayoutTest(TransactionTestCase):
    # Use TransactionTestCase NOT TestCase
    # Reason: TestCase wraps everything in one transaction which prevents
    # select_for_update() from working correctly across threads.
    # TransactionTestCase commits each operation so locks work properly.

    def setUp(self):
        # Create merchant
        self.merchant = Merchant.objects.create(
            name='Test Merchant',
            email='test@merchant.com'
        )
        # Create bank account
        self.bank_account = BankAccount.objects.create(
            merchant=self.merchant,
            account_number='1234567890',
            ifsc_code='HDFC0001234',
            account_holder_name='Test User',
            is_default=True
        )
        # Give merchant exactly 10000 paise balance
        LedgerEntry.objects.create(
            merchant=self.merchant,
            entry_type='credit',
            amount_paise=10000,
            description='Test credit'
        )

    def test_concurrent_payouts_no_overdraft(self):
        """
        Two simultaneous 6000 paise requests on 10000 paise balance.
        Exactly one must succeed, one must fail.
        Final balance must never go negative.
        """
        results = []
        errors = []

        def attempt_payout(idempotency_key):
            try:
                payout = create_payout(
                    merchant=self.merchant,
                    amount_paise=6000,
                    bank_account=self.bank_account,
                    idempotency_key_str=idempotency_key
                )
                results.append(('success', payout.id))
            except InsufficientFundsError as e:
                errors.append(('insufficient_funds', str(e)))
            except Exception as e:
                errors.append(('error', str(e)))

        # Fire two threads simultaneously
        thread1 = threading.Thread(target=attempt_payout, args=('key-thread-1',))
        thread2 = threading.Thread(target=attempt_payout, args=('key-thread-2',))

        thread1.start()
        thread2.start()
        thread1.join()
        thread2.join()

        # Assert exactly one succeeded
        self.assertEqual(len(results), 1, f"Expected 1 success, got {len(results)}: {results}")

        # Assert exactly one failed with insufficient funds
        self.assertEqual(len(errors), 1, f"Expected 1 error, got {len(errors)}: {errors}")
        self.assertEqual(errors[0][0], 'insufficient_funds')

        # Assert balance never went negative
        final_balance = get_available_balance(self.merchant)
        self.assertGreaterEqual(final_balance, 0, f"Balance went negative: {final_balance}")

        # Assert only one PayoutRequest was created
        payout_count = PayoutRequest.objects.filter(merchant=self.merchant).count()
        self.assertEqual(payout_count, 1, f"Expected 1 payout, got {payout_count}")

        # Assert ledger integrity: sum of credits minus debits equals balance
        from django.db.models import Sum, Case, When, F, BigIntegerField
        ledger_balance = LedgerEntry.objects.filter(merchant=self.merchant).aggregate(
            balance=Sum(
                Case(
                    When(entry_type='credit', then=F('amount_paise')),
                    When(entry_type='debit', then=-F('amount_paise')),
                    output_field=BigIntegerField()
                )
            )
        )['balance'] or 0
        self.assertEqual(ledger_balance, final_balance, "Ledger balance does not match calculated balance")

        print(f"\n✓ Concurrency test passed")
        print(f"  Success: {results}")
        print(f"  Rejected: {errors}")
        print(f"  Final balance: {final_balance} paise")
        print(f"  Payouts created: {payout_count}")
