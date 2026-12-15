# Parth Vora – Django Portfolio

A modern, responsive developer portfolio built with **Django + SQLite**. Everything you see on the
site (profile, skills, education, projects, certifications, resume) is stored in the database and
edited from a custom **admin dashboard** – no code changes needed.

## Features

- Dark / light theme, sticky navbar, mobile menu, smooth scrolling, scroll animations, loader, back-to-top
- Sections: Home, About, Skills (animated bars), Education (timeline), Projects (+ detail pages), Certifications / Experience, Contact
- Contact form saved to SQLite, with validation, honeypot, anti-bot timer, per-IP rate limit and duplicate detection
- Resume stored **privately** (no public file URL) and served through a download button
- Admin dashboard with message / project / skill / certification counts, recent messages and activity
- Admin login lockout after 5 failed attempts, configurable admin URL, CSRF protection, upload validation

## Project structure

```
manage.py
requirements.txt
.env.example            -> copy to .env
config/                 settings, urls, wsgi/asgi
portfolio/              models, admin, views, forms, validators, tests
  management/commands/load_sample_data.py
templates/              base.html, portfolio/*, admin/index.html (dashboard), 404/500
static/css/style.css    all public styles
static/js/main.js       all public JavaScript
sample_data/            your resume PDF used by load_sample_data
media/                  public uploads (profile photo, project images)   [created at runtime]
private_media/          private uploads (resume)                          [created at runtime]
db.sqlite3              the database                                      [created by migrate]
```

## Step-by-step setup (Windows / macOS / Linux, VS Code)

1. **Install Python 3.10+** from python.org (tick "Add Python to PATH" on Windows).
2. **Unzip** the project and open the folder in VS Code (`File > Open Folder`).
3. **Open the terminal** in VS Code (`Terminal > New Terminal`).
4. **Create a virtual environment**
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - macOS / Linux: `python3 -m venv venv` then `source venv/bin/activate`
5. **Install dependencies:** `pip install -r requirements.txt`
6. **Create your settings file:** copy `.env.example` to `.env` (keep `DJANGO_DEBUG=True` while developing).
7. **Create the database:** `python manage.py migrate`
8. **Load your portfolio content** (from your resume): `python manage.py load_sample_data`
   - Safe to run again: it only creates missing records and never overwrites or deletes yours.
   - Use your own resume file with `python manage.py load_sample_data --resume path\to\resume.pdf`
9. **Create your admin account:** `python manage.py createsuperuser` (choose a strong password – it is stored hashed).
10. **Run the site:** `python manage.py runserver`
    - Website: http://127.0.0.1:8000/
    - Admin: http://127.0.0.1:8000/admin/ (the link is intentionally **not** shown on the public site)

In VS Code you can also press **F5** and choose **"Django: run portfolio"** (select the venv with `Python: Select Interpreter`).

## Managing content in the admin

| You want to…                  | Go to                                                                 |
|-------------------------------|-----------------------------------------------------------------------|
| Edit name, title, photo, bio, social links | **Profile** (tick *Show contact details* to publish email/phone) |
| Add / edit / delete projects  | **Projects** (upload image, GitHub and live-demo links, publish toggle) |
| Skills and categories         | **Skill categories** (add skills inline) or **Skills**                |
| Education, certifications, experience | **Education**, **Certifications**, **Experience**             |
| Read messages                 | **Contact messages** – search, filter by status/date, mark read/unread, delete |
| Replace your resume           | **Resumes > Add** – the newest active upload replaces the old one     |

Buttons for GitHub / Live Demo / social links only appear when you fill in a URL, so there are no dead links.
The **Experience** section only appears once you add an entry.

## Things to review before publishing

- **Skill percentages** are starting estimates – set them to your real level in the admin.
- **Career goals / technical interests / about text** were written from your resume; edit them to your own words.
- **LinkedIn** (`linkedin.com/in/parth-vora-861488327`) and your **profile photo** (`sample_data/profile.jpg`) are loaded by
  `load_sample_data`. On an existing profile it fills these two only if they are blank. Change either any time in *Profile*
  (the photo shows in the hero and About sections; a square-ish photo with your face near the top works best).
- **Project GitHub / live links** are empty (not in your resume). Add them in *Projects*.
- Your email and phone are stored but **hidden** on the site until you tick *Show contact details*.
- Icons and fonts load from Google Fonts and the Bootstrap Icons CDN, so the site needs internet access to look its best.

## Running the checks and tests

```
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py test
```

## Back up the database

The whole database is the single file `db.sqlite3`; uploads are in `media/` and `private_media/`.

1. Stop the server (Ctrl+C).
2. Copy the files:
   - Windows: `mkdir db_backups` then `copy db.sqlite3 db_backups\db_2026-12-15.sqlite3`
   - macOS / Linux: `mkdir -p db_backups && cp db.sqlite3 db_backups/db_$(date +%F).sqlite3`
3. Also copy the `media/` and `private_media/` folders.
4. Optional JSON export: `python manage.py dumpdata portfolio --indent 2 > backup.json` (restore with `loaddata backup.json`).

To restore: stop the server, replace `db.sqlite3` with a backup copy, start again.

## Going live (production checklist)

1. In `.env` (or real environment variables) set `DJANGO_DEBUG=False`, a long random `DJANGO_SECRET_KEY`,
   `DJANGO_ALLOWED_HOSTS=yourdomain.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://yourdomain.com`.
2. Change `DJANGO_ADMIN_URL` to something private, e.g. `my-secret-panel/`.
3. Once HTTPS works, set `DJANGO_HTTPS=True` (secure cookies, HTTPS redirect, HSTS).
4. Run `python manage.py collectstatic` and serve `staticfiles/` and `media/` with your web server
   (nginx/Apache) or a host such as PythonAnywhere. **Never** serve `private_media/`.
5. Run `python manage.py check --deploy` and fix anything it reports.
6. Behind a reverse proxy, the per-IP rate limit sees the proxy's address – configure your proxy to
   pass the real client IP before relying on it.

## Troubleshooting

- *Styles missing / unstyled page*: make sure `DJANGO_DEBUG=True` in `.env` when using `runserver`.
- *"DisallowedHost"*: add your host name to `DJANGO_ALLOWED_HOSTS`.
- *Admin lockout message*: wait 15 minutes, or restart the server.
- *Images won't upload*: JPG / PNG / WEBP up to 3 MB; resume PDF / DOC / DOCX up to 5 MB.
