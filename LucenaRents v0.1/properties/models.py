from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from accounts.models import LUCENA_BARANGAYS
from .utils import property_image_upload_path


AMENITY_CHOICES = [
    ('Wi-Fi Ready', 'Wi-Fi Ready'),
    ('Own Electric Submeter', 'Own Electric Submeter'),
    ('Own Water Submeter', 'Own Water Submeter'),
    ('Aircon Provision', 'Aircon Provision'),
    ('Gated & CCTV Secured', 'Gated & CCTV Secured'),
    ('Parking Space', 'Parking Space'),
    ('Laundry / Drying Area', 'Laundry / Drying Area'),
    ('Private Kitchen / Sink', 'Private Kitchen / Sink'),
    ('Furnished / Semi-Furnished', 'Furnished / Semi-Furnished'),
    ('Near Jeepney / Tricycle Route', 'Near Jeepney / Tricycle Route'),
    ('Pet Friendly', 'Pet Friendly'),
]


class Property(models.Model):
    class PropertyType(models.TextChoices):
        APARTMENT = 'APARTMENT', 'Apartment'
        BOARDING_HOUSE = 'BOARDING_HOUSE', 'Boarding House'
        BEDSPACE = 'BEDSPACE', 'Bedspace / Shared Room'
        STUDIO = 'STUDIO', 'Studio Unit'
        HOUSE = 'HOUSE', 'House for Rent'
        DORM = 'DORM', 'Student Dormitory'

    class AvailabilityStatus(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        RESERVED = 'RESERVED', 'Reserved'
        OCCUPIED = 'OCCUPIED', 'Occupied'

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='properties')
    title = models.CharField(max_length=160)
    property_type = models.CharField(max_length=25, choices=PropertyType.choices, default=PropertyType.APARTMENT)
    barangay = models.CharField(max_length=80, choices=LUCENA_BARANGAYS, default='Ibabang Dupay')
    street_address = models.CharField(max_length=255)
    landmarks = models.CharField(max_length=200, blank=True, help_text="e.g., 5 mins walk from SM City Lucena / MSEUF")
    monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(100)])
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    bedrooms = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(0), MaxValueValidator(30)])
    bathrooms = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(20)])
    floors = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(20)])
    floor_area_sqm = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    max_occupants = models.PositiveSmallIntegerField(default=2, validators=[MinValueValidator(1), MaxValueValidator(50)])

    amenities = models.CharField(max_length=500, blank=True)
    house_rules = models.TextField(blank=True)
    description = models.TextField()
    contact_number = models.CharField(max_length=20)

    availability_status = models.CharField(max_length=15, choices=AvailabilityStatus.choices, default=AvailabilityStatus.AVAILABLE)
    is_approved = models.BooleanField(default=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Properties'

    def __str__(self):
        return f"{self.title} - Brgy. {self.barangay} (PHP {self.monthly_rent}/mo)"

    @property
    def primary_image(self):
        primary = self.images.filter(is_primary=True).first()
        return primary or self.images.first()

    @property
    def ordered_images(self):
        return self.images.order_by('-is_primary', 'display_order', 'id')

    @property
    def amenities_list(self):
        if not self.amenities:
            return []
        return [item.strip() for item in self.amenities.split(',') if item.strip()]

    @property
    def average_rating(self):
        avg = self.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else None

    @property
    def review_count(self):
        return self.reviews.count()


class PropertyImage(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=property_image_upload_path)
    caption = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'display_order', 'id']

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


class PropertyReview(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='property_reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('property', 'reviewer')
        ordering = ['-created_at']
