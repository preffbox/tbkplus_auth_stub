# accounts/signals.py
from django.contrib.auth.models import Group
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import InternalAttractorLink

GROUP_NAME = 'internal_attractor'

def _sync_user_group(user):
    """
    Добавить/удалить пользователя из группы internal_attractor
    в зависимости от наличия активных связок.
    """
    has_active = InternalAttractorLink.objects.filter(user=user, active=True).exists()
    group, _ = Group.objects.get_or_create(name=GROUP_NAME)
    if has_active:
        user.groups.add(group)
    else:
        user.groups.remove(group)

def _maybe_clear_client_agent(link: InternalAttractorLink):
    """
    Если есть активная внутренняя связка, обнуляем поле agent/agent_name у клиента,
    чтобы не было одновременного привлечения агентом и сотрудником.
    """
    client = link.client
    if link.active and (getattr(client, 'agent', None) is not None or getattr(client, 'agent_name', '')):
        client.agent = None
        client.agent_name = ''
        client.save(update_fields=['agent', 'agent_name'])

@receiver(post_save, sender=InternalAttractorLink)
def on_link_saved(sender, instance, **kwargs):
    _sync_user_group(instance.user)
    _maybe_clear_client_agent(instance)

@receiver(post_delete, sender=InternalAttractorLink)
def on_link_deleted(sender, instance, **kwargs):
    _sync_user_group(instance.user)
    # Восстановление агента умышленно не делаем — это управляется вручную.
