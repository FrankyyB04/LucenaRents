import os
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from properties.models import Property, PropertyImage
from interactions.models import Conversation, Message, RentalRecord, UserReview, ViewingRequest


class Command(BaseCommand):
    help = "Seeds LucenaRents with role-separated admin, landlord, and renter accounts plus realistic Lucena City listings."

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'role': User.Role.ADMIN,
                'email': 'admin@lucenarents.ph',
                'first_name': 'LucenaRents',
                'last_name': 'Admin',
                'phone_number': '09170000001',
                'barangay': 'Poblacion (Barangay 1-11)',
                'is_staff': True,
                'is_superuser': True,
                'landlord_status': User.LandlordStatus.APPROVED,
                'landlord_verified_at': timezone.now(),
                'terms_accepted': True,
            }
        )
        if created:
            admin_user.set_password('AdminPass@2026')
            admin_user.save()

        landlord1, created = User.objects.get_or_create(
            username='landlord_franco',
            defaults={
                'role': User.Role.LANDLORD,
                'email': 'franco.landlord@lucenarents.ph',
                'first_name': 'Franco',
                'last_name': 'Berina',
                'phone_number': '09171234561',
                'barangay': 'Ibabang Dupay',
                'bio': 'Verified property owner managing clean apartments and boarding houses near SM City Lucena and MSEUF.',
                'landlord_status': User.LandlordStatus.APPROVED,
                'government_id_type': User.IDType.PHILSYS,
                'government_id_number': 'PSN-4829-1920-8831',
                'landlord_verified_at': timezone.now(),
                'terms_accepted': True,
            }
        )
        if created:
            landlord1.set_password('Landlord@2026')
            landlord1.save()

        landlord2, created = User.objects.get_or_create(
            username='landlord_beniza',
            defaults={
                'role': User.Role.LANDLORD,
                'email': 'beniza.homes@lucenarents.ph',
                'first_name': 'Beniza',
                'last_name': 'Macato',
                'phone_number': '09171234562',
                'barangay': 'Gulang-Gulang',
                'bio': 'Offering peaceful family apartments and student-friendly spaces in Brgy. Gulang-Gulang and Isabang.',
                'landlord_status': User.LandlordStatus.APPROVED,
                'government_id_type': User.IDType.BARANGAY,
                'government_id_number': 'BP-LUC-2026-0412',
                'landlord_verified_at': timezone.now(),
                'terms_accepted': True,
            }
        )
        if created:
            landlord2.set_password('Landlord@2026')
            landlord2.save()

        renter1, created = User.objects.get_or_create(
            username='renter_john',
            defaults={
                'role': User.Role.RENTER,
                'email': 'john.cobreh@lucenarents.ph',
                'first_name': 'John',
                'last_name': 'Cobreh',
                'phone_number': '09171234563',
                'barangay': 'Bocohan',
                'bio': 'IT student & young professional looking for a quiet place near Lucena city center.',
                'landlord_status': User.LandlordStatus.NONE,
                'terms_accepted': True,
            }
        )
        if created:
            renter1.set_password('Renter@2026')
            renter1.save()

        sample_listings = [
            {
                'landlord': landlord1,
                'title': 'Modern 2-Bedroom Apartment near SM City Lucena',
                'property_type': Property.PropertyType.APARTMENT,
                'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'barangay': 'Ibabang Dupay',
                'street_address': '42 Maharlika Highway, Dona Aurora Subd.',
                'landmark': '4 mins walk to SM City Lucena & Grand Central Terminal',
                'latitude': 13.941200,
                'longitude': 121.628900,
                'monthly_rent': 9500,
                'security_deposit': 9500,
                'advance_months': 1,
                'bedrooms': 2,
                'bathrooms': 1,
                'max_occupants': 4,
                'floor_count': 2,
                'floor_area_sqm': 48,
                'description': 'Newly renovated two-bedroom apartment with private balcony, tiled living and dining area, built-in kitchen cabinets, own Meralco and PrimeWater sub-meters, and gated motorcycle parking.',
                'amenities': ['wifi', 'own_cr', 'kitchen', 'parking', 'cctv', 'submeter'],
                'house_rules': 'No loud music after 10:00 PM. Small indoor pets allowed upon approval.',
                'contact_phone': '09171234561',
                'img': 'placeholder-1.jpg',
            },
            {
                'landlord': landlord1,
                'title': 'Enverga University Student Boarding House (Aircon)',
                'property_type': Property.PropertyType.BOARDING_HOUSE,
                'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'barangay': 'Ibabang Dupay',
                'street_address': '18 University Site Road',
                'landmark': '3 mins walk to Manuel S. Enverga University Foundation (MSEUF)',
                'latitude': 13.945600,
                'longitude': 121.631100,
                'monthly_rent': 3800,
                'security_deposit': 3800,
                'advance_months': 1,
                'bedrooms': 1,
                'bathrooms': 1,
                'max_occupants': 2,
                'floor_count': 2,
                'floor_area_sqm': 18,
                'description': 'Clean, safe, and well-ventilated student room with inverter air-conditioning, study desk, fiber Wi-Fi, shared pantry, and 24/7 CCTV coverage.',
                'amenities': ['wifi', 'aircon', 'laundry', 'cctv', 'furnished'],
                'house_rules': 'Curfew at 11:00 PM for security. Visitors permitted in the lobby until 8:00 PM.',
                'contact_phone': '09171234561',
                'img': 'placeholder-2.jpg',
            },
            {
                'landlord': landlord2,
                'title': 'Cozy Studio Suite with Kitchenette & Balcony',
                'property_type': Property.PropertyType.STUDIO,
                'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'barangay': 'Gulang-Gulang',
                'street_address': '105 Red V Road, Villa San Jose',
                'landmark': 'Near Pacific Mall Lucena & Quezon Medical Center',
                'latitude': 13.954500,
                'longitude': 121.615500,
                'monthly_rent': 6500,
                'security_deposit': 6500,
                'advance_months': 1,
                'bedrooms': 1,
                'bathrooms': 1,
                'max_occupants': 2,
                'floor_count': 1,
                'floor_area_sqm': 28,
                'description': 'Bright studio apartment ideal for young professionals or couples. Features private tiled bathroom, granite kitchen sink counter, laundry drying area, and peaceful subdivision environment.',
                'amenities': ['wifi', 'own_cr', 'kitchen', 'laundry', 'submeter'],
                'house_rules': 'Minimum 6-month lease contract. No smoking inside the unit.',
                'contact_phone': '09171234562',
                'img': 'placeholder-3.jpg',
            },
            {
                'landlord': landlord2,
                'title': 'Spacious 3-Bedroom Family House in Isabang',
                'property_type': Property.PropertyType.HOUSE,
                'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'barangay': 'Isabang',
                'street_address': 'Block 7 Lot 14, Camella Homes Lucena',
                'landmark': 'Along Diversion Road, 6 mins to Lucena City Proper',
                'latitude': 13.944000,
                'longitude': 121.579000,
                'monthly_rent': 16000,
                'security_deposit': 16000,
                'advance_months': 1,
                'bedrooms': 3,
                'bathrooms': 2,
                'max_occupants': 6,
                'floor_count': 2,
                'floor_area_sqm': 85,
                'description': 'Two-storey gated family home with covered carport, dirty kitchen, laundry area, and 24-hour subdivision roving security.',
                'amenities': ['own_cr', 'kitchen', 'parking', 'laundry', 'cctv', 'pet_friendly'],
                'house_rules': 'Family or working professionals preferred. Subdivision HOA rules apply.',
                'contact_phone': '09171234562',
                'img': 'placeholder-4.jpg',
            },
            {
                'landlord': landlord1,
                'title': 'Affordable Female Bedspace near Pacific Mall',
                'property_type': Property.PropertyType.BEDSPACE,
                'availability_status': Property.AvailabilityStatus.RESERVED,
                'barangay': 'Ibabang Iyam',
                'street_address': '77 M.L. Tagarao Extension',
                'landmark': 'Walking distance to Pacific Mall & Sacred Heart College',
                'latitude': 13.933500,
                'longitude': 121.606500,
                'monthly_rent': 2200,
                'security_deposit': 2200,
                'advance_months': 1,
                'bedrooms': 1,
                'bathrooms': 2,
                'max_occupants': 4,
                'floor_count': 2,
                'floor_area_sqm': 22,
                'description': 'Budget-friendly bedspace inclusive of water, basic electricity, individual steel locker, foam mattress, and high-speed Wi-Fi.',
                'amenities': ['wifi', 'laundry', 'cctv', 'furnished'],
                'house_rules': 'Female tenants only. Keep common bathrooms clean after use.',
                'contact_phone': '09171234561',
                'img': 'placeholder-2.jpg',
            },
            {
                'landlord': landlord2,
                'title': '1-Bedroom Loft Apartment in Bocohan',
                'property_type': Property.PropertyType.APARTMENT,
                'availability_status': Property.AvailabilityStatus.AVAILABLE,
                'barangay': 'Bocohan',
                'street_address': '29 Bocohan Provincial Road',
                'landmark': 'Near Calayan Educational Foundation Inc. (CEFI)',
                'latitude': 13.946500,
                'longitude': 121.596000,
                'monthly_rent': 5800,
                'security_deposit': 5800,
                'advance_months': 1,
                'bedrooms': 1,
                'bathrooms': 1,
                'max_occupants': 3,
                'floor_count': 2,
                'floor_area_sqm': 32,
                'description': 'High-ceiling loft apartment with wooden staircase, spacious sleeping loft, private CR, kitchen counter, and secure motorcycle parking.',
                'amenities': ['own_cr', 'kitchen', 'parking', 'submeter'],
                'house_rules': '1 month advance, 1 month deposit. Ideal for CEFI students or staff.',
                'contact_phone': '09171234562',
                'img': 'placeholder-1.jpg',
            },
        ]

        created_props = []
        for data in sample_listings:
            img_name = data.pop('img')
            prop, prop_created = Property.objects.get_or_create(
                title=data['title'],
                defaults=data
            )
            created_props.append(prop)
            if prop_created or prop.images.count() == 0:
                img_path = os.path.join(settings.BASE_DIR, 'static', 'images', img_name)
                if os.path.exists(img_path):
                    with open(img_path, 'rb') as f:
                        prop_img = PropertyImage(property=prop, is_primary=True, order=0)
                        prop_img.image.save(img_name, File(f), save=True)

        if created_props:
            conv, c_created = Conversation.objects.get_or_create(
                property=created_props[0],
                renter=renter1,
                defaults={'landlord': landlord1, 'deal_stage': Conversation.DealStage.VIEWING_ARRANGED}
            )
            if c_created:
                Message.objects.create(
                    conversation=conv,
                    sender=renter1,
                    body="Hi Franco! I'm interested in the 2-Bedroom Apartment near SM City Lucena. Is it still available for viewing this weekend?"
                )
                Message.objects.create(
                    conversation=conv,
                    sender=landlord1,
                    body="Hi John! Yes, it is still available. Water is metered separately via PrimeWater and Meralco has its own sub-meter. Saturday at 2:00 PM works great!"
                )
            ViewingRequest.objects.get_or_create(
                property=created_props[0],
                renter=renter1,
                defaults={
                    'preferred_date': timezone.now().date() + timezone.timedelta(days=2),
                    'preferred_time': '02:00 PM',
                    'notes': 'Would like to check mobile signal strength and motorcycle parking slot.',
                    'status': ViewingRequest.Status.APPROVED,
                    'landlord_note': 'Confirmed! Meet at the front gate along Maharlika Highway.'
                }
            )

            UserReview.objects.get_or_create(
                reviewed_user=landlord1,
                reviewer=renter1,
                role_reviewed=UserReview.RoleReviewed.LISTER,
                defaults={
                    'rating': 5,
                    'comment': 'Very responsive and transparent about Meralco and PrimeWater sub-meters. Smooth viewing schedule near SM Lucena!'
                }
            )
            UserReview.objects.get_or_create(
                reviewed_user=renter1,
                reviewer=landlord1,
                role_reviewed=UserReview.RoleReviewed.RENTER,
                defaults={
                    'rating': 5,
                    'comment': 'Punctual during property viewing, polite, and communicates clearly.'
                }
            )
            if len(created_props) >= 2:
                RentalRecord.objects.get_or_create(
                    property=created_props[1],
                    renter=renter1,
                    landlord=landlord1,
                    status=RentalRecord.Status.CURRENT,
                    defaults={
                        'start_date': timezone.now().date() - timezone.timedelta(days=45),
                        'monthly_rent': created_props[1].monthly_rent,
                        'notes': 'Active semester lease near MSEUF'
                    }
                )
            if len(created_props) >= 6:
                RentalRecord.objects.get_or_create(
                    property=created_props[5],
                    renter=renter1,
                    landlord=landlord2,
                    status=RentalRecord.Status.COMPLETED,
                    defaults={
                        'start_date': timezone.now().date() - timezone.timedelta(days=240),
                        'end_date': timezone.now().date() - timezone.timedelta(days=60),
                        'monthly_rent': created_props[5].monthly_rent,
                        'notes': 'Completed 6-month lease in Brgy. Bocohan'
                    }
                )

        self.stdout.write(self.style.SUCCESS("LucenaRents v0.4.4 database seeded successfully!"))
