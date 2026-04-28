# Playto Payout Engine Explainer

This document outlines the architectural decisions and implementation details for the Playto Payout Engine. The system is designed for high concurrency, strict financial integrity, and resilience against failures, utilizing Django, PostgreSQL, and Celery.

## 1. The Ledger

**Balance Calculation Query:**
```python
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
```

**Why did you model credits and debits this way?**
This append-only ledger model ensures an immutable audit trail of every financial movement. Immutability is critical in fintech; we never delete or overwrite financial data, making it easy to reconstruct historical states and investigate discrepancies.

**Why not store balance as a field on Merchant?**
Storing balance as a single mutable field on the `Merchant` model creates a massive single point of failure and contention. It requires constant updating, making it highly susceptible to race conditions under concurrent load, even with atomic increments. Calculating the balance dynamically from the source of truth (the ledger entries) guarantees accuracy.

**Why BigIntegerField in paise and not DecimalField in rupees?**
Floating-point arithmetic introduces precision errors (e.g., `0.1 + 0.2 = 0.30000000000000004`). In financial systems, exact precision is mandatory. By using `BigIntegerField` and storing all amounts in the smallest currency unit (paise), we perform all math using integer arithmetic, entirely eliminating rounding errors and ensuring absolute accuracy.

## 2. The Lock

**The exact code that prevents two concurrent payouts from overdrawing:**
```python
@transaction.atomic
def create_payout(merchant, amount_paise, bank_account, idempotency_key_str):
    locked_merchant = Merchant.objects.select_for_update().get(id=merchant.id)
    balance = get_available_balance(locked_merchant)
    if balance < amount_paise:
        raise InsufficientFundsError(
            f"Insufficient balance. Available: {balance} paise, Requested: {amount_paise} paise"
        )
    # ... create payout and ledger entry
```

**What database primitive it relies on:**
This relies on PostgreSQL's row-level locking via the `SELECT ... FOR UPDATE` clause.

**What would happen without the lock?**
Without row-level locking, two concurrent requests could both check the balance simultaneously, see that enough funds exist, and both proceed to deduct funds. This classic race condition (Time-of-check to time-of-use, TOCTOU) would result in a negative balance and the merchant overdrawing their account.

**Why select_for_update() and not Python-level locking?**
Python-level locking (like `threading.Lock`) only works within a single application process. In a production environment with multiple web worker processes or horizontally scaled servers, Python locks are completely ineffective. Database-level locking (`select_for_update`) guarantees mutual exclusion across the entire distributed system.

## 3. The Idempotency

**How does the system know it has seen a key before?**
The system checks the `IdempotencyKey` table before processing any payout.
```python
try:
    idem_obj = IdempotencyKey.objects.get(key=idempotency_key, merchant=merchant)
    return Response(idem_obj.response_body, status=idem_obj.response_status)
except IdempotencyKey.DoesNotExist:
    pass
```

**What is the unique_together constraint doing?**
```python
class Meta:
    unique_together = [('key', 'merchant')]
```
This database-level constraint guarantees that a specific `key` can only exist once for a given `merchant`. It prevents race conditions from creating duplicate idempotency records.

**What happens if two requests with the same key arrive simultaneously?**
Both requests might pass the initial `.get()` check if neither has saved yet. However, when they try to save the payout and the `IdempotencyKey`, the database's `unique_together` constraint will cause one of them to throw an `IntegrityError` at the database level.

**How is the IntegrityError handled?**
```python
except IntegrityError:
    idem_obj = IdempotencyKey.objects.get(key=idempotency_key, merchant=merchant)
    return Response(idem_obj.response_body, status=idem_obj.response_status)
```
The second request catches the `IntegrityError`, knows the first request won the race, and simply fetches and returns the result of the first request.

**Keys are scoped per merchant — why does this matter?**
Scoping keys per merchant prevents collisions between different clients. Merchant A generating a UUID "1234" shouldn't block Merchant B who coincidentally also generated UUID "1234". It ensures idempotency is properly sandboxed.

## 4. The State Machine

**The LEGAL_TRANSITIONS dict:**
```python
LEGAL_TRANSITIONS = {
    'pending': ['processing'],
    'processing': ['completed', 'failed'],
    'completed': [],
    'failed': []
}
```

**Where exactly is failed-to-completed blocked?**
It is blocked inside `validate_transition`, which is called by `transition_payout_status`:
```python
def validate_transition(current_status, new_status):
    allowed = LEGAL_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise ValueError(f"Illegal transition from {current_status} to {new_status}")
```
If a payout is `'failed'`, `LEGAL_TRANSITIONS.get('failed', [])` returns an empty list `[]`. Trying to transition to `'completed'` raises the `ValueError`.

**What happens to funds when a payout fails?**
Funds are returned to the merchant by creating a new `'credit'` LedgerEntry for the payout amount.
```python
@transaction.atomic
def mark_payout_failed(payout_id):
    # ... transition status to failed
    LedgerEntry.objects.create(
        merchant=payout.merchant,
        entry_type='credit',
        amount_paise=payout.amount_paise,
        # ...
    )
```

**Why must the status transition and fund return be atomic?**
They are wrapped in `@transaction.atomic`. If they weren't, the system could fail midway—e.g., the status updates to `'failed'`, but the server crashes before creating the credit ledger entry. The merchant's funds would be permanently lost in a "ghost" state. Atomicity guarantees both happen, or neither happens.

## 5. The AI Audit

The AI initially suggested calculating balance like this:

```python
# AI's wrong version
merchant = Merchant.objects.get(id=merchant_id)
entries = LedgerEntry.objects.filter(merchant=merchant)
balance = sum(e.amount_paise if e.entry_type == 'credit' else -e.amount_paise for e in entries)
if balance >= amount_paise:
    # proceed
```

**Why this is wrong:**
1. **Race Condition (No Lock):** It fetches the merchant without a lock (`select_for_update`).
2. **Memory Inefficiency:** It loads every single `LedgerEntry` for the merchant into Python memory to calculate the sum, which will crash the server as the ledger grows.

**What happens if two requests hit simultaneously with this code:**
If a merchant has a 10,000 paise balance and two requests for 6,000 paise arrive at the exact same time:
1. Request A calculates balance in Python: 10,000.
2. Request B calculates balance in Python: 10,000.
3. Request A sees 10,000 >= 6,000 and proceeds to deduct.
4. Request B sees 10,000 >= 6,000 and proceeds to deduct.
The merchant successfully withdraws 12,000 paise from a 10,000 balance, leaving the system with a negative balance of -2,000 paise.

**What you replaced it with:**
```python
@transaction.atomic
def create_payout(merchant, amount_paise, bank_account, idempotency_key_str):
    locked_merchant = Merchant.objects.select_for_update().get(id=merchant.id)
    balance = get_available_balance(locked_merchant) # Uses DB Aggregate Sum
    if balance < amount_paise:
        raise InsufficientFundsError(...)
```

**Why the replacement is correct:**
1. `select_for_update()` places a row-level lock on the `Merchant` in PostgreSQL. When Request A hits this line, Request B is forced to wait until Request A's transaction completes.
2. The balance is calculated inside the database using `aggregate(Sum(...))`, pushing the computation to PostgreSQL which is highly optimized for this, rather than loading thousands of rows into Python RAM.
3. Because Request B waited for Request A to finish, by the time Request B checks the balance, it sees the updated 4,000 paise balance and correctly raises `InsufficientFundsError`.

---

## Running the project

1. Install dependencies: `pip install -r requirements.txt`
2. Run database migrations: `python manage.py migrate`
3. Start Redis (for Celery): `redis-server`
4. Start the Celery worker: `celery -A core worker -l info`
5. Start the Celery beat scheduler (optional, for retries): `celery -A core beat -l info`
6. Run the Django development server: `python manage.py runserver`
7. Run the test suite: `python manage.py test`
