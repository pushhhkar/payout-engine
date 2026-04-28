import os
import textwrap

base_path = r'c:\Users\pushk\OneDrive\Desktop\payout engine\playto-payout\backend'

files = {
    'requirements.txt': '''\
django>=4.2
djangorestframework>=3.14
psycopg2-binary>=2.9
celery>=5.3
redis>=5.0
django-cors-headers>=4.3
python-dotenv>=1.0
''',
    '.env.example': '''\
SECRET_KEY=your-secret-key-here
DEBUG=True
DATABASE_URL=postgresql://postgres:password@localhost:5432/playto_payout
REDIS_URL=redis://localhost:6379/0
ALLOWED_HOSTS=localhost,127.0.0.1
''',
    '.env': '''\
SECRET_KEY=fallback-secret-key-for-local-dev-123
DEBUG=True
DATABASE_URL=postgresql://postgres:password@localhost:5432/playto_payout
REDIS_URL=redis://localhost:6379/0
ALLOWED_HOSTS=localhost,127.0.0.1
''',
    '.gitignore': '''\
.env
__pycache__
*.pyc
venv/
.DS_Store
*.sqlite3
''',
    'core/__init__.py': '''\
from .celery import app as celery_app

__all__ = ('celery_app',)
''',
    'core/settings.py': '''\
import os
from pathlib import Path
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY', 'default-key')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    'rest_framework',
    'corsheaders',
    
    'merchants.apps.MerchantsConfig',
    'payouts.apps.PayoutsConfig',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

db_url = os.environ.get("DATABASE_URL", "postgresql://postgres:password@localhost:5432/playto_payout")
db_info = urllib.parse.urlparse(db_url)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': db_info.path.lstrip('/'),
        'USER': db_info.username,
        'PASSWORD': db_info.password,
        'HOST': db_info.hostname,
        'PORT': db_info.port,
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
]

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    )
}

CELERY_BROKER_URL = os.environ.get('REDIS_URL')
CELERY_TIMEZONE = TIME_ZONE
''',
    'core/urls.py': '''\
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path('admin/', admin.site.urls),
]
''',
    'core/celery.py': '''\
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'retry-stuck-payouts': {
        'task': 'payouts.tasks.retry_stuck_payouts',
        'schedule': 30.0,
    },
}
''',
    'merchants/models.py': '''\
from django.db import models

class Merchant(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

class BankAccount(models.Model):
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name='bank_accounts')
    account_number = models.CharField(max_length=50)
    ifsc_code = models.CharField(max_length=20)
    account_holder_name = models.CharField(max_length=255)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.account_holder_name} - {self.account_number[-4:]}"

class LedgerEntry(models.Model):
    ENTRY_TYPES = [
        ('credit', 'Credit'),
        ('debit', 'Debit'),
    ]
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name='ledger_entries')
    entry_type = models.CharField(max_length=10, choices=ENTRY_TYPES)
    amount_paise = models.BigIntegerField()  # always in paise, never float
    description = models.CharField(max_length=255)
    payout = models.ForeignKey(
        'payouts.PayoutRequest', 
        null=True, 
        blank=True, 
        on_delete=models.PROTECT, 
        related_name='ledger_entries'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['merchant', 'created_at']),
            models.Index(fields=['merchant', 'entry_type']),
        ]

    def __str__(self):
        return f"{self.entry_type} of {self.amount_paise} paise for {self.merchant.name}"
''',
    'merchants/admin.py': '''\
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
''',
    'merchants/apps.py': '''\
from django.apps import AppConfig

class MerchantsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'merchants'
''',
    'merchants/management/__init__.py': '',
    'merchants/management/commands/__init__.py': '',
    'merchants/management/commands/seed_data.py': '''\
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
''',
    'payouts/models.py': '''\
from django.db import models

class PayoutRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    merchant = models.ForeignKey('merchants.Merchant', on_delete=models.PROTECT, related_name='payouts')
    bank_account = models.ForeignKey('merchants.BankAccount', on_delete=models.PROTECT)
    amount_paise = models.BigIntegerField()  # always in paise, never float
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    attempt_count = models.IntegerField(default=0)
    failure_reason = models.CharField(max_length=500, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['merchant', 'status']),
            models.Index(fields=['status', 'updated_at']),
        ]

    def __str__(self):
        return f"Payout #{self.id} - {self.amount_paise} paise - {self.status}"

class IdempotencyKey(models.Model):
    key = models.CharField(max_length=255)
    merchant = models.ForeignKey('merchants.Merchant', on_delete=models.CASCADE)
    response_body = models.JSONField()
    response_status = models.IntegerField()
    payout = models.ForeignKey(
        PayoutRequest, 
        null=True, 
        blank=True, 
        on_delete=models.SET_NULL, 
        related_name='idempotency_keys'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('key', 'merchant')]
        indexes = [
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"IdempotencyKey {self.key} for {self.merchant.name}"
''',
    'payouts/admin.py': '''\
from django.contrib import admin
from .models import PayoutRequest, IdempotencyKey

@admin.register(PayoutRequest)
class PayoutRequestAdmin(admin.ModelAdmin):
    list_display = ('merchant', 'amount_paise', 'status', 'attempt_count', 'created_at', 'updated_at')

@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(admin.ModelAdmin):
    list_display = ('key', 'merchant', 'response_status', 'created_at')
''',
    'payouts/apps.py': '''\
from django.apps import AppConfig

class PayoutsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'payouts'
''',
    'manage.py': '''\
#!/usr/bin/env python
import os
import sys

def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()
'''
}

for path, cnt in files.items():
    fp = os.path.join(base_path, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(cnt)

print('All files written.')
