import os
from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import PropertyImage


@receiver(post_delete, sender=PropertyImage)
def auto_delete_property_image_file(sender, instance, **kwargs):
    if instance.image and os.path.isfile(instance.image.path):
        try:
            os.remove(instance.image.path)
        except OSError:
            pass
