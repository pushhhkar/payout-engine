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
