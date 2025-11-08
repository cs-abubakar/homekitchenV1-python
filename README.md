# Home Kitchen - Canteen Management System

A production-ready Django 5 web application for digitizing canteen meal subscriptions and payments for students.

## Features

- **Student Management**: Track students with unique usernames (Student ID or WeChat ID)
- **Subscription Packages**:
  - ONE_TIME (Brunch only) - ¥500/month
  - TWO_TIME (Brunch + Dinner) - ¥280/month
- **Payment Tracking**: Record payments via Cash, WeChat Pay, or Alipay
- **Extra Orders**: Track items ordered outside subscription packages
- **Dashboard**: Real-time KPIs and analytics
- **Reports**: CSV export functionality with filters
- **Auto Status Updates**: Subscriptions automatically marked as ACTIVE/EXPIRING_SOON/EXPIRED

## Tech Stack

- **Backend**: Python 3.11+, Django 5.0.6
- **API**: Django REST Framework
- **Database**: SQLite (local) / PostgreSQL (production)
- **Frontend**: Django Templates + Tailwind CSS (CDN)
- **Deployment**: Render-ready with gunicorn

## Project Structure

```
homekitchenV1-python/
├── manage.py
├── requirements.txt
├── Procfile
├── .env.example
├── homekitchen/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── canteen/              # Main app
    ├── models.py         # Student, Subscription, Payment, ExtraOrder
    ├── admin.py          # Customized admin interface
    ├── views.py          # Dashboard, reports, student views
    ├── services.py       # Business logic
    ├── serializers.py    # DRF serializers
    ├── urls.py
    ├── templates/        # HTML templates
    ├── management/
    │   └── commands/
    │       ├── update_subscription_statuses.py
    │       └── seed_demo.py
    └── tests.py
```

## Local Development Setup

### 1. Clone and Setup

```bash
cd /home/user/homekitchenV1-python

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings (default values work for local dev)
# For local development, leave DATABASE_URL empty to use SQLite
```

### 3. Database Setup

```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Seed demo data (creates users, students, subscriptions, payments)
python manage.py seed_demo
```

### 4. Run Development Server

```bash
python manage.py runserver
```

Visit:
- **Main App**: http://127.0.0.1:8000/
- **Admin**: http://127.0.0.1:8000/admin/

### Demo User Credentials

After running `seed_demo`, you can login with:

| Username | Password | Role | Permissions |
|----------|----------|------|-------------|
| admin | Admin!234 | Superuser | Full access |
| manager | Manager!234 | Manager | Read-only access |
| cashier | Cashier!234 | Cashier | Add payments, subscriptions |

## Key Management Commands

### Update Subscription Statuses

Run daily to update subscription statuses based on dates:

```bash
python manage.py update_subscription_statuses
```

This command:
- Marks subscriptions as EXPIRED if end_date has passed
- Marks subscriptions as EXPIRING_SOON if expiring within 7 days
- Updates ACTIVE status for all others

### Seed Demo Data

Populate database with sample data:

```bash
python manage.py seed_demo
```

Creates:
- 3 user groups (Admin, Manager, Cashier)
- 3 demo users
- 5 demo students
- Sample subscriptions (active, expiring, expired)
- Sample payments and extra orders

## Application Routes

| Route | Description | Auth Required |
|-------|-------------|---------------|
| `/` or `/dashboard/` | Dashboard with KPIs | Yes |
| `/students/` | List all students | Yes |
| `/students/<id>/` | Student detail page | Yes |
| `/reports/` | Export reports (CSV) | Yes |
| `/admin/` | Django admin | Staff only |
| `/api/kpis/` | KPIs JSON endpoint | Yes |
| `/api/revenue/daily/` | Daily revenue data | Yes |
| `/api/packages/distribution/` | Package distribution | Yes |
| `/api/expiring-soon/` | Expiring subscriptions | Yes |

## Dashboard Features

The main dashboard (`/dashboard/`) displays:

**KPI Cards:**
- Active Packages count
- Expiring Soon (≤7 days) count
- Expired count
- Revenue this month (from payments)
- Extra Orders revenue this month

**Tables:**
- Subscriptions expiring in next 7 days
- Recent 10 payments

## Reports & Exports

Access `/reports/` to export CSV files:

1. **Students Report**: All students with details
2. **Subscriptions Report**: Filter by status, package type, date range
3. **Payments Report**: Filter by payment method, date range
4. **Extra Orders Report**: Filter by date range
5. **Revenue Summary**: Total revenue breakdown

## Admin Panel Features

The Django admin (`/admin/`) includes:

**Student Admin:**
- Search by username, full_name, phone
- Filter by active status
- Bulk activate/deactivate actions

**Subscription Admin:**
- Search by student username/name
- Filter by status, package type, dates
- Color-coded status badges
- Bulk renew action

**Payment Admin:**
- Search by student, reference number
- Filter by payment method
- Link to related subscription

**Extra Order Admin:**
- Search by student, item name
- Filter by date

## Deployment to Render

### 1. Prepare Repository

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

### 2. Create Render Web Service

1. Go to [Render Dashboard](https://dashboard.render.com/)
2. Click "New +" → "Web Service"
3. Connect your repository
4. Configure:
   - **Name**: home-kitchen (or your choice)
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn homekitchen.wsgi`

### 3. Add Environment Variables

In Render dashboard, add:

```
DEBUG=False
SECRET_KEY=<generate-a-secure-random-key>
ALLOWED_HOSTS=.onrender.com
TIME_ZONE=Asia/Shanghai
```

### 4. Add Database (Optional - PostgreSQL)

If you want to use PostgreSQL instead of SQLite:

1. Create PostgreSQL database on Render
2. Copy the Internal Database URL
3. Add to environment variables:
   ```
   DATABASE_URL=<your-postgres-url>
   ```

### 5. Post-Deployment Setup

After deployment, run these commands via Render Shell:

```bash
# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Seed demo data (optional)
python manage.py seed_demo
```

### 6. Setup Daily Status Updates (Cron)

Option A: Use Render Cron Jobs (recommended)
- Create a new Cron Job in Render
- Command: `python manage.py update_subscription_statuses`
- Schedule: Daily at midnight

Option B: Manual execution
- Run via Render Shell when needed

## Database

### Local Development (SQLite)
- Default configuration uses SQLite
- Database file: `db.sqlite3` in project root
- No additional setup required

### Production (PostgreSQL)
- Set `DATABASE_URL` environment variable
- Automatically uses PostgreSQL via dj-database-url

## Testing

Run the test suite:

```bash
# Run all tests
python manage.py test

# Run specific test module
python manage.py test canteen.tests.StudentModelTest

# Run with coverage (install coverage first)
pip install coverage
coverage run --source='.' manage.py test
coverage report
```

## Business Logic

### Subscription Pricing
- ONE_TIME: ¥500 (includes Brunch)
- TWO_TIME: ¥280 (includes Brunch + Dinner)
- Prices configurable in `canteen/services.py`

### Subscription Duration
- Default: 30 days
- Configurable in `canteen/services.py`

### Status Rules
- **ACTIVE**: More than 7 days until expiry
- **EXPIRING_SOON**: 7 days or less until expiry
- **EXPIRED**: Past end_date

### Subscription Constraints
- Students can have only ONE active subscription at a time
- Creating a new subscription auto-expires existing active ones
- Status auto-computed on save and via daily command

## Security Notes

- CSRF protection enabled
- All views require authentication
- Role-based permissions (Admin, Manager, Cashier)
- No file uploads (manual entry only)
- Password validation enabled
- Input sanitization via Django forms

## Troubleshooting

### Database Issues
```bash
# Reset database (development only!)
rm db.sqlite3
python manage.py migrate
python manage.py seed_demo
```

### Static Files Not Loading
```bash
# Collect static files
python manage.py collectstatic --noinput
```

### Permission Errors
```bash
# Recreate permissions
python manage.py migrate --run-syncdb
```

## Support & Documentation

- Django Documentation: https://docs.djangoproject.com/
- DRF Documentation: https://www.django-rest-framework.org/
- Render Documentation: https://render.com/docs

## License

Proprietary - Internal Use Only

## Changelog

### v1.0.0 (Initial Release)
- Student management
- Subscription packages (ONE_TIME, TWO_TIME)
- Payment tracking (Cash, WeChat Pay, Alipay)
- Extra orders
- Dashboard with KPIs
- CSV export reports
- Django admin customizations
- Auto status updates
- Demo data seeding
