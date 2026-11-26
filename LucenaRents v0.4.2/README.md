# LucenaRents v0.4.2 — Lucena City Rental Marketplace

Built directly on top of **LucenaRents v0.3**, preserving all existing models, database records, photo sliders, collapsible sticky timeline sidebar, dual Renter/Lister reputation system, in-chat ratings, and privacy/blocking controls while introducing **v0.4.2** enhancements:

## What's New in v0.4.2
1. **Member / Admin Portal Mode Switcher (`/accounts/login/` & `/accounts/admin-login/`)**:
   - Seamless toggle between **Member Log In** and **Admin Portal** directly on the login screen.
   - Enforces staff/superuser permission checks and routes administrators straight to the Admin Command Center.
2. **Admin Command Center Listing Moderation (`/dashboard/admin/`)**:
   - Live property inventory filter (`prop_q`) by title, Lucena barangay, or lister username/name.
   - One-click **Publish / Unpublish** moderation toggle (`admin_toggle_property_publish`) with automatic lister notifications.
3. **Soft, Modern UI Consistency**:
   - Unified crisp vector SVG iconography across the navigation bar and collapsible explore sidebar.
   - Dedicated Admin Panel shortcuts in the sidebar rail, shortcut list, user dropdown, and footer.

## Local Setup
```bash
python -m venv venv
# Windows: venv\Scripts\activate | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
*(Optional: run `python manage.py seed_lucenarents` to re-populate demo Lucena City listings.)*
