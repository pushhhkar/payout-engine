from django.core.management.base import BaseCommand
from merchants.models import Merchant, BankAccount, LedgerEntry

class Command(BaseCommand):
    help = 'Seeds initial test data'

    def handle(self, *args, **kwargs):
        m1, _ = Merchant.objects.get_or_create(
            email="rajesh@designstudio.com",
            defaults={"name": "Rajesh Design Studio"}
        )
        b1, _ = BankAccount.objects.get_or_create(
            merchant=m1, account_number="1234567890",
            defaults={"ifsc_code": "HDFC0001234", "is_default": True, "account_holder_name": "Rajesh Kumar"}
        )
        LedgerEntry.objects.get_or_create(merchant=m1, amount_paise=150000, description="Payment received - Invoice #INV-2024-001 from Acme Corp", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m1, amount_paise=200000, description="Payment received - Invoice #INV-2024-002 from TechGlobal Inc", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m1, amount_paise=75000, description="Payment received - Invoice #INV-2024-003 from StartupXYZ", defaults={"entry_type": "credit"})

        m2, _ = Merchant.objects.get_or_create(
            email="priya@freelancedev.com",
            defaults={"name": "Priya Freelance Dev"}
        )
        b2, _ = BankAccount.objects.get_or_create(
            merchant=m2, account_number="9876543210",
            defaults={"ifsc_code": "ICIC0005678", "is_default": True, "account_holder_name": "Priya Sharma"}
        )
        LedgerEntry.objects.get_or_create(merchant=m2, amount_paise=300000, description="Payment received - Project milestone 1 from ClientABC", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m2, amount_paise=120000, description="Payment received - Project milestone 2 from ClientABC", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m2, amount_paise=80000, description="Payment received - Consulting fees from DevAgency", defaults={"entry_type": "credit"})

        m3, _ = Merchant.objects.get_or_create(
            email="kumar@digitalagency.com",
            defaults={"name": "Kumar Digital Agency"}
        )
        b3, _ = BankAccount.objects.get_or_create(
            merchant=m3, account_number="5555666677",
            defaults={"ifsc_code": "SBIN0009012", "is_default": True, "account_holder_name": "Kumar Verma"}
        )
        LedgerEntry.objects.get_or_create(merchant=m3, amount_paise=500000, description="Payment received - Monthly retainer from GlobalBrand", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m3, amount_paise=250000, description="Payment received - Project delivery from EcomCo", defaults={"entry_type": "credit"})
        LedgerEntry.objects.get_or_create(merchant=m3, amount_paise=180000, description="Payment received - Invoice #INV-2024-007 from RetailChain", defaults={"entry_type": "credit"})

        self.stdout.write("✓ 3 merchants created")
        self.stdout.write("✓ 3 bank accounts created")
        self.stdout.write("✓ 9 ledger entries created")
        self.stdout.write("✓ Total credits seeded: 1655000 paise (16550.00 rupees)")
