# LucenaRents v0.4.4 — Lucena City Rental Marketplace

Built directly on top of **LucenaRents v0.4.3**, preserving the warm coral-crimson & bone-white aesthetic, photo sliders, interactive Lucena City map, dual Renter/Lister reputation system, and privacy/blocking controls while introducing **v0.4.4** role-separated portals and dashboards:

## What's New in v0.4.4
1. **Strict Three-Role Architecture (`Renter`, `Landlord`, `Admin`)**:
   - **Registration Role Selector (`/accounts/register/`)**: Members explicitly register as either a **Renter** or a **Landlord**, with custom migration `accounts/migrations/0003_user_role.py` safely classifying existing accounts.
   - **Role-Based Home Routing**: Signing in or clicking the brand logo / **Home** routes each role directly to its dedicated primary workspace (`/` public discovery & map for Renters, `/dashboard/landlord/` for Landlords, and `/dashboard/admin/` for Admins).
2. **Streamlined Renter Discovery Experience**:
   - Removes all property-listing CTAs, "+ List a Property" shortcuts, and lister verification links from Renter navigation, hero banners, and sidebars while keeping full discovery, interactive map exploration, Saved Homes, Recently Viewed, and in-chat messaging intact.
3. **Full-Width Landlord Studio (`/dashboard/landlord/`) & Verification Gate**:
   - Opens directly to the Landlord Listings & Workspace dashboard without the renter explore sidebar.
   - Organizes management views into clean horizontal tabs (**My Listings**, **Tenants & Leases**, **Viewing Requests**).
   - **Lucena-Bounded Pin-Drop Picker (`/properties/create/` & `/properties/<id>/edit/`)**: Click or drag a pin strictly inside Lucena City bounds, auto-centering when switching Lucena barangays.
   - **Verification Gate**: Unverified Landlords save new listings as drafts until an administrator approves their ID verification, automatically publishing queued drafts on approval.
4. **Full-Width Admin Command Center (`/dashboard/admin/`)**:
   - Removes the renter explore sidebar and the external Django Database Admin link, organizing moderation into clean horizontal tabs (**Pending Verifications**, **Open Reports**, **Member Accounts**, **Property Inventory**, **Support Inbox**).

## Local Setup
```bash
python -m venv venv
# Windows: venv\Scripts\activate | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
*(Optional: run `python manage.py seed_lucenarents` to populate demo Lucena City accounts and listings.)*
