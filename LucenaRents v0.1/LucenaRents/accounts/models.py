from django.contrib.auth.models import AbstractUser
from django.db import models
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
    ('Other / Outside Lucena', 'Other / Outside Lucena City'),
]


class User(AbstractUser):
    class LandlordStatus(models.TextChoices):
        NONE = 'NONE', 'Renter Only'
        PENDING = 'PENDING', 'Pending Landlord Verification'
        APPROVED = 'APPROVED', 'Verified Landlord'
        SUSPENDED = 'SUSPENDED', 'Landlord Privileges Suspended'

    class IDType(models.TextChoices):
        PHILSYS = 'PhilSys National ID', 'PhilSys National ID'
        DRIVERS = "Driver's License", "Driver's License"
        UMID = 'UMID / SSS / GSIS', 'UMID / SSS / GSIS'
        PASSPORT = 'Philippine Passport', 'Philippine Passport'
        BARANGAY = 'Barangay Clearance / Business Permit', 'Barangay Clearance / Business Permit'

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
    def can_publish_listings(self):
        if self.is_account_suspended or not self.is_active:
            return False
        return self.is_superuser or self.landlord_status == self.LandlordStatus.APPROVED

    @property
    def is_locked_out(self):
        if self.locked_until and timezone.now() < self.locked_until:
            return True
        return False
