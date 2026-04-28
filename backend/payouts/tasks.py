import random
import logging
from celery import shared_task
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from .models import PayoutRequest
from .services import transition_payout_status, mark_payout_failed, validate_transition

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def process_payout(self, payout_id):
    try:
        # STEP 1: Fetch and validate payout inside transaction.atomic() with select_for_update()
        with transaction.atomic():
            try:
                payout = PayoutRequest.objects.select_for_update().get(id=payout_id)
            except PayoutRequest.DoesNotExist:
                logger.warning(f"Payout {payout_id} not found")
                return

            if payout.status != 'pending':
                logger.warning(f"Payout {payout_id} already picked up with status {payout.status}")
                return

            # STEP 2: Transition to processing inside same transaction.atomic()
            try:
                transition_payout_status(payout, 'processing')
                logger.info(f"Payout {payout_id} moved to processing")
            except ValueError as e:
                logger.error(f"Illegal transition for payout {payout_id}: {str(e)}")
                return

        # STEP 3: Simulate bank response OUTSIDE the transaction
        roll = random.random()
        logger.info(f"Payout {payout_id} bank roll: {roll:.4f}")

        # STEP 4a: SUCCESS path (roll < 0.70)
        if roll < 0.70:
            with transaction.atomic():
                payout = PayoutRequest.objects.select_for_update().get(id=payout_id)
                if payout.status != 'processing':
                    logger.warning(f"Payout {payout_id} expected status processing but got {payout.status}")
                    return
                transition_payout_status(payout, 'completed')
                logger.info(f"Payout {payout_id} completed successfully")

        # STEP 4b: FAILURE path (0.70 <= roll < 0.90)
        elif roll < 0.90:
            mark_payout_failed(payout_id)
            logger.info(f"Payout {payout_id} failed — funds returned to merchant balance")

        # STEP 4c: HANG path (roll >= 0.90)
        else:
            logger.info(f"Payout {payout_id} hanging in processing — retry worker will handle")

    except Exception as exc:
        # STEP 5: Wrap entire task body in try/except Exception as exc
        logger.error(f"Error processing payout {payout_id}", exc_info=True)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

@shared_task
def retry_stuck_payouts():
    # STEP 1: Find stuck payouts
    cutoff = timezone.now() - timedelta(seconds=30)
    stuck_payouts = PayoutRequest.objects.filter(
        status='processing', 
        updated_at__lt=cutoff, 
        attempt_count__lt=3
    )
    
    count = stuck_payouts.count()
    if count > 0:
        logger.info(f"Found {count} stuck payouts")
        
        # STEP 2: For each stuck payout
        for payout in stuck_payouts:
            payout.attempt_count += 1
            payout.save(update_fields=['attempt_count'])
            
            countdown = 2 ** payout.attempt_count
            process_payout.apply_async(args=[payout.id], countdown=countdown)
            logger.info(f"Retrying payout {payout.id} attempt {payout.attempt_count} with countdown {countdown}s")
    else:
        # STEP 3: After loop
        logger.debug("No stuck payouts found")
