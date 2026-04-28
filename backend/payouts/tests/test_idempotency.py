# payouts/tests/test_idempotency.py

from django.test import TestCase
from rest_framework.test import APIClient
from merchants.models import Merchant, BankAccount, LedgerEntry
from payouts.models import PayoutRequest, IdempotencyKey

class IdempotencyTest(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create merchant 1
        self.merchant1 = Merchant.objects.create(
            name='Merchant One',
            email='merchant1@test.com'
        )
        self.bank_account1 = BankAccount.objects.create(
            merchant=self.merchant1,
            account_number='1111111111',
            ifsc_code='HDFC0001111',
            account_holder_name='Merchant One',
            is_default=True
        )
        LedgerEntry.objects.create(
            merchant=self.merchant1,
            entry_type='credit',
            amount_paise=100000,
            description='Test credit merchant 1'
        )

        # Create merchant 2
        self.merchant2 = Merchant.objects.create(
            name='Merchant Two',
            email='merchant2@test.com'
        )
        self.bank_account2 = BankAccount.objects.create(
            merchant=self.merchant2,
            account_number='2222222222',
            ifsc_code='ICIC0002222',
            account_holder_name='Merchant Two',
            is_default=True
        )
        LedgerEntry.objects.create(
            merchant=self.merchant2,
            entry_type='credit',
            amount_paise=100000,
            description='Test credit merchant 2'
        )

    def _make_payout_request(self, merchant_id, bank_account_id, amount_paise, idempotency_key):
        return self.client.post(
            '/api/v1/payouts/',
            data={'amount_paise': amount_paise, 'bank_account_id': bank_account_id},
            format='json',
            HTTP_X_MERCHANT_ID=str(merchant_id),
            HTTP_IDEMPOTENCY_KEY=idempotency_key
        )

    def test_same_key_returns_same_payout(self):
        """
        Posting with the same idempotency key twice must return
        identical response and create only one payout.
        """
        key = 'test-idempotency-key-001'

        # First request
        response1 = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=10000,
            idempotency_key=key
        )
        self.assertEqual(response1.status_code, 201)

        # Second request with same key
        response2 = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=10000,
            idempotency_key=key
        )
        self.assertEqual(response2.status_code, 201)

        # Responses must be identical
        self.assertEqual(response1.data['id'], response2.data['id'])
        self.assertEqual(response1.data['amount_paise'], response2.data['amount_paise'])

        # Only one payout must exist in database
        payout_count = PayoutRequest.objects.filter(merchant=self.merchant1).count()
        self.assertEqual(payout_count, 1, f"Expected 1 payout, got {payout_count}")

        # Only one idempotency key record must exist
        key_count = IdempotencyKey.objects.filter(
            key=key,
            merchant=self.merchant1
        ).count()
        self.assertEqual(key_count, 1, f"Expected 1 idempotency key, got {key_count}")

        print(f"\n✓ Idempotency test passed")
        print(f"  Both responses returned payout id: {response1.data['id']}")
        print(f"  Payouts in DB: {payout_count}")

    def test_different_keys_create_different_payouts(self):
        """
        Two different idempotency keys must create two separate payouts.
        """
        response1 = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=10000,
            idempotency_key='unique-key-001'
        )
        response2 = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=10000,
            idempotency_key='unique-key-002'
        )

        self.assertEqual(response1.status_code, 201)
        self.assertEqual(response2.status_code, 201)
        self.assertNotEqual(response1.data['id'], response2.data['id'])

        payout_count = PayoutRequest.objects.filter(merchant=self.merchant1).count()
        self.assertEqual(payout_count, 2)

        print(f"\n✓ Different keys test passed")
        print(f"  Payout 1 id: {response1.data['id']}")
        print(f"  Payout 2 id: {response2.data['id']}")

    def test_idempotency_keys_scoped_per_merchant(self):
        """
        Same key used by two different merchants must create two separate payouts.
        Keys are scoped per merchant — not global.
        """
        shared_key = 'shared-key-across-merchants'

        response1 = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=10000,
            idempotency_key=shared_key
        )
        response2 = self._make_payout_request(
            merchant_id=self.merchant2.id,
            bank_account_id=self.bank_account2.id,
            amount_paise=10000,
            idempotency_key=shared_key
        )

        self.assertEqual(response1.status_code, 201)
        self.assertEqual(response2.status_code, 201)
        self.assertNotEqual(response1.data['id'], response2.data['id'])

        # Each merchant should have their own payout
        merchant1_payouts = PayoutRequest.objects.filter(merchant=self.merchant1).count()
        merchant2_payouts = PayoutRequest.objects.filter(merchant=self.merchant2).count()
        self.assertEqual(merchant1_payouts, 1)
        self.assertEqual(merchant2_payouts, 1)

        print(f"\n✓ Key scoping test passed")
        print(f"  Merchant 1 payout id: {response1.data['id']}")
        print(f"  Merchant 2 payout id: {response2.data['id']}")

    def test_missing_idempotency_key_returns_400(self):
        """
        Request without Idempotency-Key header must be rejected with 400.
        """
        response = self.client.post(
            '/api/v1/payouts/',
            data={'amount_paise': 10000, 'bank_account_id': self.bank_account1.id},
            format='json',
            HTTP_X_MERCHANT_ID=str(self.merchant1.id)
        )
        self.assertEqual(response.status_code, 400)
        print(f"\n✓ Missing key test passed — got 400 as expected")

    def test_insufficient_funds_returns_400(self):
        """
        Payout request exceeding balance must return 400.
        """
        response = self._make_payout_request(
            merchant_id=self.merchant1.id,
            bank_account_id=self.bank_account1.id,
            amount_paise=999999999,
            idempotency_key='overdraft-test-key'
        )
        self.assertEqual(response.status_code, 400)
        print(f"\n✓ Insufficient funds test passed — got 400 as expected")
