from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from accounts.models import LUCENA_BARANGAYS


AMENITY_CHOICES = [
    ('wifi', 'High-Speed Wi-Fi'),
    ('aircon', 'Air Conditioning'),
    ('own_cr', 'Private Comfort Room (CR)'),
    ('kitchen', 'Kitchen / Cooking Area'),
    ('parking', 'Motor / Car Parking'),
    ('laundry', 'Laundry / Drying Area'),
    ('cctv', '24/7 CCTV & Gated Security'),
    ('pet_friendly', 'Pet Friendly'),
    ('furnished', 'Semi / Fully Furnished'),
    ('submeter', 'Own Electric & Water Sub-meter'),
]


class Property(models.Model):
    class PropertyType(models.TextChoices):
        APARTMENT = 'APARTMENT', 'Apartment'
        BOARDING_HOUSE = 'BOARDING_HOUSE', 'Boarding House'
        BEDSPACE = 'BEDSPACE', 'Bedspace'
        STUDIO = 'STUDIO', 'Studio Unit'
        HOUSE = 'HOUSE', 'Single-Family House'
        DORM = 'DORM', 'Student Dormitory'

    class AvailabilityStatus(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        RESERVED = 'RESERVED', 'Reserved'
        OCCUPIED = 'OCCUPIED', 'Occupied'

    landlord = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='properties')
    title = models.CharField(max_length=120)
    property_type = models.CharField(max_length=25, choices=PropertyType.choices, default=PropertyType.APARTMENT)
    availability_status = models.CharField(max_length=20, choices=AvailabilityStatus.choices, default=AvailabilityStatus.AVAILABLE)

    barangay = models.CharField(max_length=80, choices=LUCENA_BARANGAYS, default='Ibabang Dupay')
    street_address = models.CharField(max_length=180)
    landmark = models.CharField(max_length=140, blank=True, help_text="e.g., Near SM City Lucena, MSEUF, Pacific Mall, Grand Central Terminal")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(500), MaxValueValidator(250000)])
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(500000)])
    advance_months = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(0), MaxValueValidator(12)])

    bedrooms = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(0), MaxValueValidator(20)])
    bathrooms = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(20)])
    max_occupants = models.PositiveSmallIntegerField(default=2, validators=[MinValueValidator(1), MaxValueValidator(30)])
    floor_count = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(15)])
    floor_area_sqm = models.PositiveIntegerField(default=24, validators=[MinValueValidator(4), MaxValueValidator(2000)])

    description = models.TextField(max_length=2500)
    amenities = models.JSONField(default=list, blank=True)
    house_rules = models.TextField(max_length=1000, blank=True)
    contact_phone = models.CharField(max_length=16, blank=True)

    is_published = models.BooleanField(default=True)
    is_archived = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Properties'

    def __str__(self):
        return f"{self.title} - Brgy. {self.barangay} (₱{self.monthly_rent:,.0f}/mo)"

    def get_absolute_url(self):
        return reverse('properties:detail', kwargs={'pk': self.pk})

    @property
    def primary_image(self):
        return self.images.order_by('-is_primary', 'order', 'id').first()

    @property
    def average_rating(self):
        avg = self.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None

    @property
    def amenity_labels(self):
        lookup = dict(AMENITY_CHOICES)
        return [lookup[code] for code in (self.amenities or []) if code in lookup]


class PropertyImage(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='properties/%Y/%m/')
    caption = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'order', 'id']

    def __str__(self):
        return f"Photo for {self.property.title} (#{self.id})"


class SavedProperty(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_properties')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='saved_by')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'property')
        ordering = ['-saved_at']


class RecentlyViewed(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recently_viewed')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='viewed_by')
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'property')
        ordering = ['-viewed_at']


class HiddenListing(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hidden_listings')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='hidden_by_users')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'property')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} hid {self.property.title}"
