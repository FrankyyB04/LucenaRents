# LucenaRents — Lucena City Rental Discovery & Management Web Application

A complete, full-stack **Python / Django** capstone web application built for renters, college students, families, and landlords in **Lucena City, Quezon Province**.

## Quick Setup & Local Run

1. **Create & activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Apply database migrations & seed demo data:**
   ```bash
   python manage.py makemigrations accounts properties interactions
   python manage.py migrate
   python manage.py seed_lucenarents
   ```

4. **Run the development server:**
   ```bash
   python manage.py runserver
   ```
   Visit **http://127.0.0.1:8000/** in your browser.

## Demo Login Accounts (Created by `seed_lucenarents`)
- **Administrator:** `admin` / `Admin@Lucena2026!`
- **Verified Landlord 1:** `landlord_maria` / `Landlord@2026!`
- **Verified Landlord 2:** `landlord_carlo` / `Landlord@2026!`
- **Renter:** `renter_juan` / `Renter@2026!`
