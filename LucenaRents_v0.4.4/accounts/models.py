from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Avg
from django.utils import timezone


LUCENA_BARANGAYS = [
    ('Ibabang Dupay', 'Barangay Ibabang Dupay'),
    ('Ilayang Dupay', 'Barangay Ilayang Dupay'),
    ('Gulang-Gulang', 'Barangay Gulang-Gulang'),
    ('Cotta', 'Barangay Cotta'),
    ('Bocohan', 'Barangay Bocohan'),
    ('Isabang', 'Barangay Isabang'),
    ('Domoit', 'Barangay Domoit'),
    ('Dalahican', 'Barangay Dalahican'),
    ('Mayao Crossing', 'Barangay Mayao Crossing'),
    ('Mayao Silangan', 'Barangay Mayao Silangan'),
    ('Mayao Kanluran', 'Barangay Mayao Kanluran'),
    ('Mayao Castillo', 'Barangay Mayao Castillo'),
    ('Mayao Parada', 'Barangay Mayao Parada'),
    ('Ibabang Iyam', 'Barangay Ibabang Iyam'),
    ('Ilayang Iyam', 'Barangay Ilayang Iyam'),
    ('Market View', 'Barangay Market View'),
    ('Ransohan', 'Barangay Ransohan'),
    ('Salinas', 'Barangay Salinas'),
    ('Talao-Talao', 'Barangay Talao-Talao'),
    ('Barra', 'Barangay Barra'),
    ('Ibabang Talim', 'Barangay Ibabang Talim'),
    ('Ilayang Talim', 'Barangay Ilayang Talim'),
    ('Poblacion (Barangay 1-11)', 'Poblacion (Barangay 1-11)'),
]


class User(AbstractUser):
    class Role(models.TextChoices):
        RENTER = 'RENTER', 'Renter'
        LANDLORD = 'LANDLORD', 'Landlord'
        ADMIN = 'ADMIN', 'Admin'

    class LandlordStatus(models.TextChoices):
        NONE = 'NONE', 'Standard Member'
        PENDING = 'PENDING', 'Verification Pending'
        APPROVED = 'APPROVED', 'Verified Lister'
        SUSPENDED = 'SUSPENDED', 'Listing Privileges Restricted'

    class IDType(models.TextChoices):
        PHILSYS = 'PhilSys National ID', 'PhilSys National ID'
        DRIVERS = "Driver's License", "Driver's License"
        UMID = 'UMID / SSS / GSIS', 'UMID / SSS / GSIS'
        PASSPORT = 'Philippine Passport', 'Philippine Passport'
        BARANGAY = 'Barangay Clearance / Business Permit', 'Barangay Clearance / Business Permit'

    role = models.CharField(max_length=15, choices=Role.choices, default=Role.RENTER)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=16, unique=True)
    barangay = models.CharField(max_length=80, choices=LUCENA_BARANGAYS, default='Ibabang Dupay')
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/%Y/%m/', blank=True, null=True)

    landlord_status = models.CharField(max_length=20, choices=LandlordStatus.choices, default=LandlordStatus.NONE)
    government_id_type = models.CharField(max_length=60, choices=IDType.choices, blank=True)
    government_id_number = models.CharField(max_length=60, blank=True)
    government_id_document = models.ImageField(upload_to='verification_ids/%Y/%m/', blank=True, null=True)
    landlord_verified_at = models.DateTimeField(null=True, blank=True)

    is_account_suspended = models.BooleanField(default=False)
    suspension_reason = models.CharField(max_length=255, blank=True)
    terms_accepted = models.BooleanField(default=False)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_joined']

    def save(self, *args, **kwargs):
        if self.is_superuser or self.is_staff:
            self.role = self.Role.ADMIN
        elif self.role == self.Role.ADMIN:
            self.is_staff = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.get_full_name() or self.email})"

    @property
    def display_name(self):
        full = self.get_full_name().strip()
        return full if full else self.username

    @property
    def initials(self):
        first = (self.first_name or self.username or "U")[:1].upper()
        last = (self.last_name or "")[:1].upper()
        return f"{first}{last}" if last else first

    @property
    def is_admin_role(self):
        return bool(self.role == self.Role.ADMIN or self.is_staff or self.is_superuser)

    @property
    def is_landlord_role(self):
        return bool(self.role == self.Role.LANDLORD and not self.is_admin_role)

    @property
    def is_renter_role(self):
        return bool(self.role == self.Role.RENTER and not self.is_admin_role)

    @property
    def home_url_name(self):
        if self.is_admin_role:
            return 'interactions:admin_dashboard'
        if self.is_landlord_role:
            return 'interactions:landlord_dashboard'
        return 'properties:landing'

    @property
    def can_manage_listings(self):
        if self.is_account_suspended or not self.is_active:
            return False
        if not (self.is_landlord_role or self.is_admin_role):
            return False
        return self.landlord_status != self.LandlordStatus.SUSPENDED

    @property
    def can_publish_listings(self):
        if not self.can_manage_listings:
            return False
        return self.is_admin_role or self.landlord_status == self.LandlordStatus.APPROVED

    @property
    def is_verified_lister(self):
        return self.is_admin_role or self.landlord_status == self.LandlordStatus.APPROVED

    @property
    def is_lister(self):
        return (
            self.is_landlord_role
            or self.properties.exists()
            or self.received_user_reviews.filter(role_reviewed='LISTER').exists()
            or self.is_verified_lister
        )

    @property
    def lister_rating_avg(self):
        avg = self.received_user_reviews.filter(role_reviewed='LISTER').aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None

    @property
    def lister_rating_count(self):
        return self.received_user_reviews.filter(role_reviewed='LISTER').count()

    @property
    def renter_rating_avg(self):
        avg = self.received_user_reviews.filter(role_reviewed='RENTER').aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None

    @property
    def renter_rating_count(self):
        return self.received_user_reviews.filter(role_reviewed='RENTER').count()

    def has_blocked(self, other_user):
        if not other_user or not self.pk or not getattr(other_user, 'pk', None):
            return False
        return UserBlock.objects.filter(blocker=self, blocked=other_user).exists()

    def is_blocked_with(self, other_user):
        if not other_user or not self.pk or not getattr(other_user, 'pk', None):
            return False
        return UserBlock.objects.filter(
            models.Q(blocker=self, blocked=other_user) | models.Q(blocker=other_user, blocked=self)
        ).exists()

    def blocked_user_ids(self):
        if not self.pk:
            return set()
        blocked_by_me = set(UserBlock.objects.filter(blocker=self).values_list('blocked_id', flat=True))
        blocking_me = set(UserBlock.objects.filter(blocked=self).values_list('blocker_id', flat=True))
        return blocked_by_me | blocking_me

    @property
    def is_locked_out(self):
        if self.locked_until and timezone.now() < self.locked_until:
            return True
        return False


class UserBlock(models.Model):
    blocker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocking')
    blocked = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocked_by')
    reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.blocker.username} blocked {self.blocked.username}"
