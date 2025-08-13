# <!-- ===== FILE: core/context_processors.py (НОВЫЙ) ===== -->
from django.conf import settings

def flags(request):
    """Пробрасываем в шаблоны флаги DEBUG и ENABLE_ACCOUNTS."""
    return {
        'DEBUG': settings.DEBUG,
        'ENABLE_ACCOUNTS': getattr(settings, 'ENABLE_ACCOUNTS', False),
    }