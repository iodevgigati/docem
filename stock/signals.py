from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from stock.models import StockItem
from supplies.models import SupplyBatch
from stock.services.orchestrator import StockOrchestrator

@receiver(post_save, sender=SupplyBatch)
def create_stock_from_batch(sender, instance, created, **kwargs):
    if created:
        StockOrchestrator.auto_add_to_stock(instance)

@receiver(post_save, sender=StockItem)
def update_location_expired_on_save(sender, instance, **kwargs):
    if instance.location:
        StockOrchestrator.sync_expired_status(instance.location)

@receiver(post_delete, sender=StockItem)
def update_location_expired_on_delete(sender, instance, **kwargs):
    if instance.location:
        StockOrchestrator.sync_expired_status(instance.location)
