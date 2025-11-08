# Render Deployment Guide for Home Kitchen

## Quick Fix for Current Error

Your deployment failed because Render is using the wrong start command. Here's how to fix it:

### Option 1: Manual Configuration (Fastest)

1. Go to your Render dashboard: https://dashboard.render.com/
2. Select your **home-kitchen** web service
3. Click **"Settings"** or **"Environment"**
4. Find **"Start Command"** field
5. Change from `gunicorn app:app` to:
   ```
   gunicorn homekitchen.wsgi
   ```
6. Click **"Save Changes"**
7. Render will automatically redeploy

### Option 2: Use render.yaml (Recommended)

The repository now includes a `render.yaml` file that automatically configures everything. To use it:

1. In Render dashboard, delete the current web service
2. Click **"New +"** → **"Blueprint"**
3. Connect your GitHub repository
4. Render will automatically detect `render.yaml` and configure correctly

## Complete Deployment Steps

### Step 1: Environment Variables

Set these in Render dashboard under **Environment**:

**Required:**
- `SECRET_KEY` - Click "Generate" to create a secure random key
- `DATABASE_URL` - Auto-populated if you add a PostgreSQL database

**Optional:**
- `DEBUG` = `False` (default, leave as is)
- `ALLOWED_HOSTS` - Not needed, auto-configured for Render

### Step 2: Add PostgreSQL Database (Recommended)

1. In Render dashboard, click **"New +"** → **"PostgreSQL"**
2. Name it: `home-kitchen-db`
3. Select free tier
4. Click **"Create Database"**
5. Go back to your web service → **Environment**
6. Add environment variable:
   - Key: `DATABASE_URL`
   - Value: Click "Link to database" and select `home-kitchen-db`

### Step 3: Configure Build & Start Commands

In your web service settings:

**Build Command:**
```bash
./build.sh
```

**Start Command:**
```bash
gunicorn homekitchen.wsgi
```

### Step 4: Deploy

Click **"Manual Deploy"** → **"Deploy latest commit"**

The build script will automatically:
- Install dependencies
- Collect static files
- Run database migrations

## Post-Deployment Setup

### Create Admin User

After successful deployment:

1. Go to Render dashboard → Your web service
2. Click **"Shell"** tab
3. Run:
   ```bash
   python manage.py createsuperuser
   ```
4. Follow prompts to create admin account

### Seed Demo Data (Optional)

To populate with sample data:

```bash
python manage.py seed_demo
```

This creates:
- 3 user groups (Admin, Manager, Cashier)
- 3 demo users
- 5 demo students
- Sample subscriptions, payments, and orders

## Access Your Application

After deployment succeeds:

- **App URL:** `https://your-service-name.onrender.com/`
- **Admin:** `https://your-service-name.onrender.com/admin/`
- **Dashboard:** `https://your-service-name.onrender.com/dashboard/`

## Troubleshooting

### Error: "ModuleNotFoundError: No module named 'app'"

**Cause:** Wrong start command
**Fix:** Change start command to `gunicorn homekitchen.wsgi`

### Error: "No such table: canteen_student"

**Cause:** Migrations not run
**Fix:** Ensure build command is `./build.sh` which runs migrations

### Static files not loading

**Cause:** STATIC_ROOT not collected
**Fix:** Build script includes `collectstatic`, redeploy

### Database connection error

**Cause:** DATABASE_URL not set
**Fix:** Link PostgreSQL database in environment variables

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes* | auto-generated | Django secret key |
| `DATABASE_URL` | No | SQLite | PostgreSQL connection string |
| `DEBUG` | No | False | Debug mode (keep False in production) |
| `ALLOWED_HOSTS` | No | auto | Comma-separated hostnames |
| `TIME_ZONE` | No | Asia/Shanghai | Application timezone |

*Render can auto-generate SECRET_KEY

## Manual Migration Commands

If you need to run migrations manually:

```bash
# In Render Shell
python manage.py migrate
python manage.py collectstatic --no-input
```

## Daily Status Update (Optional)

To keep subscription statuses current, set up a cron job:

1. Create new **Cron Job** in Render
2. Name: `update-subscription-statuses`
3. Command: `python manage.py update_subscription_statuses`
4. Schedule: `0 0 * * *` (daily at midnight)

## Using SQLite (Not Recommended for Production)

If you want to use SQLite instead of PostgreSQL:

1. Don't set `DATABASE_URL` environment variable
2. **Warning:** SQLite databases on Render are ephemeral and will be deleted on redeploys

For production, **always use PostgreSQL**.

## Monitoring

Check your application health:

```bash
# In Render Shell
python manage.py check --deploy
```

## Support

- Render Docs: https://render.com/docs
- Django Docs: https://docs.djangoproject.com/
- Project README: See README.md in repository

## Quick Command Reference

```bash
# Create superuser
python manage.py createsuperuser

# Seed demo data
python manage.py seed_demo

# Update subscription statuses
python manage.py update_subscription_statuses

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --no-input

# Check deployment issues
python manage.py check --deploy

# Run tests
python manage.py test
```

## Success Checklist

- [ ] PostgreSQL database created and linked
- [ ] SECRET_KEY environment variable set
- [ ] Start command: `gunicorn homekitchen.wsgi`
- [ ] Build command: `./build.sh`
- [ ] Deployment successful (green check)
- [ ] Admin user created
- [ ] Can access `/admin/` and login
- [ ] Dashboard loads at `/dashboard/`
- [ ] Students page loads at `/students/`

---

**Need Help?** Check the Render troubleshooting docs: https://render.com/docs/troubleshooting-deploys
