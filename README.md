# LucenaRents — Lucena City Rental Marketplace

<p align="left">
  <img src="LucenaRents/static/images/lucenarents-icon.png" alt="LucenaRents Logo" width="56" height="56">
</p>

**LucenaRents** is a full-stack residential rental marketplace and tenancy management platform built specifically for **Lucena City, Quezon, Philippines**. It connects renters with verified local landlords across 23 Lucena City barangays—combining interactive barangay discovery, direct inquiry messaging, in-chat home viewing scheduling, deal-stage tracking, and complete lease lifecycle management.

---

## Key Features

### 1. Property Discovery & Interactive Barangay Map
* **Lucena City Focused Browsing:** Filter apartments, boarding houses, bedspaces, single-family homes, and rooms across **23 Lucena City barangays** (e.g., Bocohan, Ibabang Dupay, Gulang-Gulang, Cotta, Dalahican, Isabang, Market View, Mayao Crossing, and more) by property type, monthly rent range, amenities, and keywords.
* **Interactive Local Map (`static/js/lucena_map.js`):** Explore listings spatially across Lucena City with custom pin markers and property previews.
* **Smart Availability Filtering:** Automatically hides `OCCUPIED` and archived properties from the landing page and main browse timeline while keeping them accessible in landlord and tenant rental records.
* **Saved Homes & Recently Viewed:** Renters can bookmark favorite properties with instant AJAX heart toggles and revisit their browsing history.

### 2. Deal-Stage Messaging & In-Chat Viewing Workflow
* **Structured Deal Pipeline:** Every inquiry thread progresses through clear deal stages (`Inquiry` $\rightarrow$ `Viewing Arranged` $\rightarrow$ `Deal's Made` $\rightarrow$ `Closed`), automatically updating property availability and creating rental records when a deal is finalized.
* **Contextual In-Chat Viewing Bar:** Once a landlord replies to an initial inquiry, renters can open the **Schedule a Home Viewing** modal directly inside the chat workspace (with unavailable/approved slots displayed) while landlords can **Accept** or **Decline** requests inline.
* **Real-Time Notifications:** Unread message and notification badge counters appear across all role navigation bars, with unopened notifications highlighted (`New`) until opened or acted upon.

### 3. Tenancy Lifecycle & Rental History
* **Renter Hub (`renter_dashboard.html`):** Tracks active leases (`CURRENT`), upcoming/past home viewings, and completed tenancies (`COMPLETED`).
* **Request to End Lease Workflow:** Active tenants can submit a move-out / end-lease request directly from their active rental or property detail view, notifying the landlord to review and confirm lease completion.
* **Preserved Rental History:** Closing a deal or completing a lease transitions active `RentalRecord` entries to `COMPLETED` rather than deleting them, keeping an auditable rental history for both parties.

### 4. Role-Based Workspaces & Verification
* **Renter Account:** Browse verified homes, save favorites, message landlords, request home viewings, leave property/user reviews, and manage active tenancies.
* **Landlord Studio (`landlord_dashboard.html`):** Create and edit property listings with multi-photo galleries, track listing views and inquiry conversion metrics, manage viewing requests, confirm leases, and submit identity/ownership documents for **Verified Lister** status.
* **Admin Moderation Dashboard (`admin_dashboard.html`):** Dedicated staff portal (`/accounts/admin-login/`) to review landlord verification submissions, moderate reported properties/users, manage user account statuses, and oversee platform activity.

### 5. Security & Session Hardening
* **Post-Logout Back-Button (`bfcache`) Protection:** Custom `SecurityHeadersAndRateLimitMiddleware` (`accounts/middleware.py`) applies `Cache-Control: no-store` headers to all HTML responses, paired with `data-authenticated` DOM tagging (`templates/base.html`) and a `pageshow` listener (`static/js/app.js`) that forces server revalidation on browser Back/Forward navigation after sign-out.
* **CSP, Rate Limiting & Role Guards:** Includes Content Security Policy headers, login/form rate limiting, custom role decorators (`@active_user_required`, `@landlord_required`, `@admin_staff_required`), and user blocking/reporting tools.

---

## Tech Stack

* **Backend:** Python 3, Django 5+
* **Frontend:** Django Templates, Vanilla JavaScript (`app.js`, `lucena_map.js`), Custom Responsive CSS (`main.css`)
* **Database:** SQLite (default for local development; configurable via `.env`)
* **Media & Static Assets:** Django `FileSystemStorage` for property photos, user avatars, and landlord verification documents

---

## Project Structure

```text
LucenaRents/
├── manage.py
├── requirements.txt
├── .env.example
├── lucenarents_project/        # Core Django project settings, root URLs, ASGI/WSGI
├── accounts/                   # Custom User model, roles, verification, middleware, auth views
├── properties/                 # Property listings, images, barangay utilities, seed command
├── interactions/               # Conversations, messages, viewing requests, rental records, notifications, reviews
├── static/
│   ├── css/main.css            # Global design system, dashboards, chat, and responsive layouts
│   ├── images/                 # Brand icon (lucenarents-icon.png) and hero/landing visuals
│   └── js/
│       ├── app.js              # Sliding nav indicator, modals, AJAX save toggles, bfcache guard
│       └── lucena_map.js       # Interactive Lucena City barangay map logic
└── templates/
    ├── base.html               # Master layout with favicon, auth state flag, navbar, and footer
    ├── includes/               # Reusable navbar, footer, sidebar, auth modals, and property cards
    ├── accounts/               # Login, admin login, registration, profile, public profile, verification
    ├── properties/             # Landing, browse timeline, property detail, create/edit form, saved
    └── interactions/           # Inbox, chat workspace, notifications, renter/landlord/admin dashboards
```

---

## Local Setup & Installation

### 1. Clone the Repository & Navigate to the Project Directory
```bash
git clone https://github.com/FrankyyB04/LucenaRents.git
cd LucenaRents/LucenaRents
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and update your secret key and debug settings as needed:
```bash
# Windows (Command Prompt)
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

### 5. Run Database Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Seed Sample Lucena City Data (Optional)
Populate the database with sample verified landlords, renters, and Lucena City rental listings:
```bash
python manage.py seed_lucenarents
```

### 7. Create an Admin Superuser (Optional)
```bash
python manage.py createsuperuser
```

### 8. Start the Development Server
```bash
python manage.py runserver
```

Visit **`http://127.0.0.1:8000/`** in your browser to explore the platform, or **`http://127.0.0.1:8000/accounts/admin-login/`** for the staff moderation dashboard.
