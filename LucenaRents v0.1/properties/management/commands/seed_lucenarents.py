import os
import shutil
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from properties.models import Property, PropertyImage, PropertyReview


class Command(BaseCommand):
    help = "Seeds LucenaRents with demo Admin, Verified Landlords, Renter, and sample Lucena City listings."

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@lucenarents.ph', 'first_name': 'LucenaRents', 'last_name': 'Administrator',
                'phone_number': '09170000001', 'barangay': 'Poblacion (Barangay 1-11)',
                'is_staff': True, 'is_superuser': True,
                'landlord_status': User.LandlordStatus.APPROVED, 'landlord_verified_at': timezone.now(), 'terms_accepted': True,
            }
        )
        if created:
            admin_user.set_password('Admin@Lucena2026!')
            admin_user.save()

        landlord1, c1 = User.objects.get_or_create(
            username='landlord_maria',
            defaults={
                'email': 'maria.santos@lucenarents.ph', 'first_name': 'Maria', 'last_name': 'Santos',
                'phone_number': '09171234501', 'barangay': 'Ibabang Dupay',
                'bio': 'Verified Lucena City property owner managing apartments and boarding houses near SM City Lucena.',
                'landlord_status': User.LandlordStatus.APPROVED, 'government_id_type': 'PhilSys National ID',
                'government_id_number': 'PSN-2026-88412', 'landlord_verified_at': timezone.now(), 'terms_accepted': True,
            }
        )
        if c1:
            landlord1.set_password('Landlord@2026!')
            landlord1.save()

        landlord2, c2 = User.objects.get_or_create(
            username='landlord_carlo',
            defaults={
                'email': 'carlo.reyes@lucenarents.ph', 'first_name': 'Carlo', 'last_name': 'Reyes',
                'phone_number': '09181234502', 'barangay': 'Gulang-Gulang',
                'bio': 'Residential apartments and student dormitories close to MSEUF.',
                'landlord_status': User.LandlordStatus.APPROVED, 'government_id_type': "Driver's License",
                'government_id_number': 'D01-22-094511', 'landlord_verified_at': timezone.now(), 'terms_accepted': True,
            }
        )
        if c2:
            landlord2.set_password('Landlord@2026!')
            landlord2.save()

        renter1, c3 = User.objects.get_or_create(
            username='renter_juan',
            defaults={
                'email': 'juan.delacruz@lucenarents.ph', 'first_name': 'Juan', 'last_name': 'Dela Cruz',
                'phone_number': '09191234503', 'barangay': 'Cotta',
                'landlord_status': User.LandlordStatus.NONE, 'terms_accepted': True,
            }
        )
        if c3:
            renter1.set_password('Renter@2026!')
            renter1.save()

        seed_media_dir = os.path.join(settings.MEDIA_ROOT, 'properties', 'seed')
        os.makedirs(seed_media_dir, exist_ok=True)
        for fname in ['placeholder-1.jpg', 'placeholder-2.jpg', 'placeholder-3.jpg', 'placeholder-4.jpg']:
            src = os.path.join(settings.BASE_DIR, 'static', 'images', fname)
            dst = os.path.join(seed_media_dir, fname)
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)

        sample_listings = [
            {
                'owner': landlord1, 'title': 'Modern 2-Bedroom Apartment near SM City Lucena',
                'property_type': Property.PropertyType.APARTMENT, 'barangay': 'Ibabang Dupay',
                'street_address': '142 Maharlika Highway, Pleasantville Subd.',
                'landmarks': '4 mins walk to SM City Lucena & Dalahican Jeepney Terminal',
                'monthly_rent': 7500, 'security_deposit': 7500, 'bedrooms': 2, 'bathrooms': 1, 'floors': 2, 'floor_area_sqm': 46.0, 'max_occupants': 4,
                'amenities': 'Wi-Fi Ready, Own Electric Submeter, Own Water Submeter, Gated & CCTV Secured, Laundry / Drying Area, Private Kitchen / Sink',
                'house_rules': '1 month advance, 1 month deposit. Quiet hours after 10:00 PM.',
                'description': 'Newly renovated two-story apartment unit in a flood-free, gated compound in Brgy. Ibabang Dupay.',
                'contact_number': landlord1.phone_number, 'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'photos': ['properties/seed/placeholder-1.jpg', 'properties/seed/placeholder-2.jpg', 'properties/seed/placeholder-3.jpg'],
            },
            {
                'owner': landlord2, 'title': 'Student-Friendly Boarding House near MSEUF',
                'property_type': Property.PropertyType.BOARDING_HOUSE, 'barangay': 'Gulang-Gulang',
                'street_address': '88 University Site Road, Brgy. Gulang-Gulang',
                'landmarks': '3 mins walk to Manuel S. Enverga University Foundation (MSEUF)',
                'monthly_rent': 3200, 'security_deposit': 3200, 'bedrooms': 1, 'bathrooms': 1, 'floors': 2, 'floor_area_sqm': 18.0, 'max_occupants': 2,
                'amenities': 'Wi-Fi Ready, Gated & CCTV Secured, Laundry / Drying Area, Near Jeepney / Tricycle Route, Furnished / Semi-Furnished',
                'house_rules': 'Ideal for students and reviewees. Gate closes at 11:00 PM.',
                'description': 'Safe, clean boarding house tailored for MSEUF students with study desk, bedframe, and fiber Wi-Fi.',
                'contact_number': landlord2.phone_number, 'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'photos': ['properties/seed/placeholder-2.jpg', 'properties/seed/placeholder-4.jpg', 'properties/seed/placeholder-1.jpg'],
            },
            {
                'owner': landlord1, 'title': 'Cozy Studio Unit with Balcony in Market View',
                'property_type': Property.PropertyType.STUDIO, 'barangay': 'Market View',
                'street_address': '25 Quezon Avenue Extension, Brgy. Market View',
                'landmarks': 'Near Lucena Public Market, Sacred Heart College & Pacific Mall',
                'monthly_rent': 4800, 'security_deposit': 4800, 'bedrooms': 1, 'bathrooms': 1, 'floors': 1, 'floor_area_sqm': 24.0, 'max_occupants': 2,
                'amenities': 'Own Electric Submeter, Own Water Submeter, Aircon Provision, Private Kitchen / Sink, Near Jeepney / Tricycle Route',
                'house_rules': 'No smoking inside the unit. Minimum 6-month stay.',
                'description': 'Well-ventilated studio apartment right at the heart of Lucena City.',
                'contact_number': landlord1.phone_number, 'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'photos': ['properties/seed/placeholder-3.jpg', 'properties/seed/placeholder-4.jpg', 'properties/seed/placeholder-2.jpg'],
            },
            {
                'owner': landlord2, 'title': 'Spacious 3-Bedroom Family House in Isabang',
                'property_type': Property.PropertyType.HOUSE, 'barangay': 'Isabang',
                'street_address': 'Block 7 Lot 12, Green Meadows Subd., Brgy. Isabang',
                'landmarks': '5 mins drive to Lucena Grand Central Terminal',
                'monthly_rent': 12500, 'security_deposit': 12500, 'bedrooms': 3, 'bathrooms': 2, 'floors': 2, 'floor_area_sqm': 85.0, 'max_occupants': 6,
                'amenities': 'Wi-Fi Ready, Own Electric Submeter, Own Water Submeter, Aircon Provision, Gated & CCTV Secured, Parking Space, Pet Friendly',
                'house_rules': 'Family or group of professionals welcome.',
                'description': 'Single-attached 2-storey home with covered carport, spacious living & dining room, and 24/7 subdivision security.',
                'contact_number': landlord2.phone_number, 'availability_status': Property.AvailabilityStatus.RESERVED,
                'photos': ['properties/seed/placeholder-4.jpg', 'properties/seed/placeholder-1.jpg', 'properties/seed/placeholder-3.jpg'],
            },
        ]

        created_props = []
        for item in sample_listings:
            photos = item.pop('photos')
            prop, is_new = Property.objects.get_or_create(title=item['title'], owner=item['owner'], defaults=item)
            created_props.append(prop)
            if is_new:
                for idx, rel_img in enumerate(photos):
                    PropertyImage.objects.create(property=prop, image=rel_img, is_primary=(idx == 0), display_order=idx)

        if created_props:
            PropertyReview.objects.get_or_create(
                property=created_props[0], reviewer=renter1,
                defaults={'rating': 5, 'comment': 'Very responsive landlord and exact match to the photos! Walking distance to SM Lucena.'}
            )

        self.stdout.write(self.style.SUCCESS("Seed complete! Logins: admin / Admin@Lucena2026! | landlord_maria / Landlord@2026! | renter_juan / Renter@2026!"))
