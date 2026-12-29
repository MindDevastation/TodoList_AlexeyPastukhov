from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from .models import Task


@receiver(m2m_changed, sender=Task.tags.through)
def enforce_same_owner(sender, instance, action, reverse, model, pk_set, using, **kwargs):
    if action == "pre_add" and pk_set and model.objects.using(using).filter(pk__in=pk_set).exclude(owner_id=instance.owner_id).exists():
        raise ValidationError("Tasks and tags must belong to the same user.")
