from django.db import models
from django.contrib.auth.models import User
from accounts.models_mixins import TimeStampedModel
from django.conf import settings
import uuid

# ==== Профиль сотрудника ====
class UserProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    department = models.CharField(max_length=100, blank=True, verbose_name="Отдел")
    position = models.CharField(max_length=100, blank=True, verbose_name="Должность")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    telegram = models.CharField(max_length=50, blank=True, verbose_name="Telegram (username)")
    email = models.EmailField(blank=True, verbose_name="Доп. email")  # основной email — в User.email
    is_head_of_client_dept = models.BooleanField(default=False, verbose_name="Руководитель отдела по работе с клиентами")
    is_head_of_customs_dept = models.BooleanField(default=False, verbose_name="Руководитель отдела ТО")

    def __str__(self):
        return f"Профиль сотрудника {self.user}"

# ==== Профиль клиента/агента ====
class ClientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='client_profile')
    company_name = models.CharField(max_length=255, verbose_name="Название компании")
    inn = models.CharField(max_length=12, verbose_name="ИНН компании")
    kpp = models.CharField(max_length=8, blank=True, verbose_name="КПП компании")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email для связи")
    telegram = models.CharField(max_length=50, blank=True, verbose_name="Telegram")
    vk = models.CharField(max_length=100, blank=True, verbose_name="VK (username или ссылка)")
    # Можно добавить другие реквизиты (ОГРН, юр. адрес и т.п.)

    def __str__(self):
        return f"Профиль клиента/агента: {self.company_name} ({self.user})"

class Agent(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='agent_profile')
    name = models.CharField(max_length=255, verbose_name="Название агента")
    address = models.CharField(max_length=255, blank=True, verbose_name="Адрес агента")
    inn = models.CharField(max_length=12, blank=True, verbose_name="ИНН агента")
    kpp = models.CharField(max_length=10, blank=True, verbose_name="КПП агента")
    contract_number = models.CharField(max_length=10, blank=True, verbose_name="№ договора")
    contract_date = models.DateField(null=True, blank=True, verbose_name="Дата договора")
    is_current = models.BooleanField(default=True, verbose_name="Действующий")
    note = models.CharField(max_length=50, blank=True, verbose_name="Примечание")

    def __str__(self):
        return self.name

# ==== Клиент (как юридическое лицо, используется для Contract) ====
class Client(TimeStampedModel):
    short_name = models.CharField(max_length=255, verbose_name="Краткое наименование")
    full_name = models.CharField(max_length=255, verbose_name="Полное наименование")
    inn = models.CharField(max_length=12, verbose_name="ИНН клиента")
    agent = models.ForeignKey(
        User, related_name='referred_clients', null=True, blank=True,
        on_delete=models.SET_NULL, verbose_name="Привлечён агентом"
    )
    payer_name = models.CharField(max_length=255, blank=True, verbose_name="Плательщик (название)")
    payer_inn = models.CharField(max_length=12, blank=True, verbose_name="ИНН плательщика")
    agent_name = models.CharField(max_length=255, blank=True, verbose_name="Привлечён агентом")
    main_manager = models.ForeignKey(
        User, related_name='clients_main_manager', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Менеджер (основной)"
    )
    backup_manager = models.ForeignKey(
        User, related_name='clients_backup_manager', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Менеджер (запасной)"
    )
    main_specialist = models.ForeignKey(
        User, related_name='clients_main_specialist', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Специалист (основной)"
    )
    backup_specialist = models.ForeignKey(
        User, related_name='clients_backup_specialist', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Специалист (запасной)"
    )

    def __str__(self):
        return f"{self.short_name} ({self.inn})"

# ==== Контракт (договор) ====
class Contract(TimeStampedModel):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='contracts', verbose_name="Клиент")
    prefix = models.CharField(max_length=4, blank=True, verbose_name="Префикс")
    number = models.CharField(max_length=20, blank=True, verbose_name="Номер")
    date = models.DateField(null=True, blank=True, verbose_name="Дата договора")

    # Клиентские реквизиты (дублируются на момент договора):
    client_short_name = models.CharField(max_length=255, blank=True, verbose_name="Краткое наименование клиента (копия)")
    client_inn = models.CharField(max_length=255, blank=True, verbose_name="ИНН клиента (копия)")
    client_full_name = models.CharField(max_length=255, blank=True, verbose_name="Полное наименование клиента (копия)")
    client_payer_inn = models.CharField(max_length=12, blank=True, verbose_name="ИНН плательщика (копия)")
    client_payer_name = models.CharField(max_length=255, blank=True, verbose_name="Плательщик (копия)")

    manager = models.CharField(max_length=50, blank=True, verbose_name="Менеджер по ВЭД")
    sales_specialist = models.CharField(max_length=50, blank=True, verbose_name="Специалист по продажам")
    client_rep_interaction = models.CharField(
        max_length=255, blank=True, verbose_name="Представитель клиента для взаимодействия"
    )
    client_rep_mail = models.CharField(
        max_length=255, blank=True, verbose_name="Представитель клиента для корреспонденции"
    )
    client_rep_payment = models.CharField(
        max_length=255, blank=True, verbose_name="Представитель клиента для оплаты"
    )

    primary_docs_email = models.EmailField(blank=True, verbose_name="E-mail для первичных документов")
    primary_docs_address = models.CharField(max_length=255, blank=True, verbose_name="Адрес для первичных документов")
    contract_features = models.TextField(blank=True, verbose_name="Особенности договора")
    client_features = models.TextField(blank=True, verbose_name="Особенности работы с клиентом")

    other_payer = models.BooleanField(default=False, verbose_name="Привлечен агентом / Другой плательщик")
    expiry_date = models.DateField(null=True, blank=True, verbose_name="Срок действия договора")
    auto_prolongation = models.BooleanField(default=False, verbose_name="Автоматическая пролонгация договора")
    comment = models.CharField(max_length=255, blank=True, verbose_name="Примечание")
    event = models.CharField(max_length=255, blank=True, verbose_name="Мероприятие со сроком")
    event_date = models.DateField(null=True, blank=True, verbose_name="Срок мероприятия")

    time_1 = models.DateTimeField(null=True, blank=True, verbose_name="Время 1")
    time_2 = models.DateTimeField(null=True, blank=True, verbose_name="Время 2")
    time_3 = models.DateTimeField(null=True, blank=True, verbose_name="Время 3")

    path = models.CharField(max_length=255, blank=True, verbose_name="Путь (к папке договора)")
    
    def __str__(self):
        return f"Договор №{self.number} от {self.date} ({self.client.short_name})"

# ==== Внутренний привлеченец (связка сотрудник ↔ клиент) ====
class InternalAttractorLink(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='internal_attractor_links',
        verbose_name="Сотрудник (внутр. привлеченец)"
    )
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='internal_attractors',
        verbose_name="Клиент"
    )
    active = models.BooleanField(default=True, verbose_name="Активно")
    comment = models.CharField(max_length=255, blank=True, verbose_name="Комментарий")

    class Meta:
        unique_together = ('user', 'client')
        verbose_name = "Внутренний привлеченец (связка)"
        verbose_name_plural = "Внутренние привлеченцы (связки)"

    def __str__(self):
        state = "актив" if self.active else "неактив"
        return f"{self.user} → {self.client} ({state})"

class PendingRegistration(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает'),
        ('approved', 'Одобрена'),
        ('denied', 'Отклонена'),
    ]
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    email = models.EmailField()
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    company_name = models.CharField(max_length=255)
    inn = models.CharField(max_length=12)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='pending_regs')
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f"{self.email} / {self.inn} — {self.status}"
