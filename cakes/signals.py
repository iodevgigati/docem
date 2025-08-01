# cakes/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CakeImage

@receiver(post_save, sender=CakeImage)
def create_cakeimage_thumbnail(sender, instance, **kwargs):
    if not instance.thumbnail:
        instance.generate_thumbnail()
        instance.save(update_fields=["thumbnail"])
