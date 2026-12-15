# 🚀 Parth Vora – Django Developer Portfolio

A modern, responsive, and database-driven developer portfolio built using **Python, Django, and SQLite**.

The portfolio comes with a custom admin dashboard that allows you to manage your profile, skills, education, projects, certifications, work experience, contact messages, and resume without modifying the source code.

## 🌐 Project Overview

- **Project Name:** Parth Vora – Developer Portfolio
- **Framework:** Django
- **Programming Language:** Python
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript
- **Admin Panel:** Custom Django Admin Dashboard
- **Responsive Design:** Desktop, Tablet, and Mobile

## ✨ Features

### 🎨 Modern UI & User Experience
- Modern and responsive portfolio design.
- Dark and light theme switching.
- Sticky navigation bar.
- Mobile-friendly navigation menu.
- Smooth scrolling and scroll animations.
- Animated loading screen.
- Back-to-top button.
- Professional developer profile sections.

### 👨‍💻 Portfolio Sections
- Home – Personal introduction and professional overview.
- About Me – Profile information and career objectives.
- Skills – Technical skills with animated progress bars.
- Education – Educational timeline.
- Projects – Project showcase with individual detail pages.
- Certifications – Professional certifications.
- Experience – Work experience details.
- Contact – Interactive contact form.
- Resume – Secure resume download.

### 🔐 Contact Form Security
- Contact messages saved in SQLite database.
- Form validation.
- Honeypot spam protection.
- Anti-bot submission timer.
- Per-IP rate limiting.
- Duplicate message detection.

### 🛠️ Admin Dashboard
- Dashboard with statistics and activity overview.
- Manage personal profile and social links.
- Add, edit, and delete projects.
- Manage technical skills and categories.
- Manage education and certifications.
- Manage work experience.
- View and manage contact messages.
- Upload and replace resume.
- Recent messages and activity tracking.

### 🔒 Security Features
- Secure admin authentication.
- Admin login lockout after 5 failed attempts.
- CSRF protection.
- Configurable admin URL.
- Secure password hashing.
- Upload file validation.
- Private resume storage.
- Environment variable configuration.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend Programming |
| Django | Web Framework |
| SQLite | Database |
| HTML5 | Website Structure |
| CSS3 | Styling and Responsive Design |
| JavaScript | Interactive Features |
| Bootstrap Icons | Icons |
| Google Fonts | Typography |
| Git & GitHub | Version Control |

## 📂 Project Structure

```text
Parth-Django-Portfolio/
│
├── manage.py
├── requirements.txt
├── .env
├── .gitignore
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── portfolio/
│   ├── models.py
│   ├── admin.py
│   ├── views.py
│   ├── forms.py
│   ├── validators.py
│   ├── tests.py
│   └── management/
│       └── commands/
│           └── load_sample_data.py
│
├── templates/
│   ├── base.html
│   ├── portfolio/
│   └── admin/
│       └── index.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
├── sample_data/
│   └── profile.jpg
│
├── media/
├── private_media/
└── db.sqlite3
```

*Note: Database and media folders may be created automatically during setup.*

## ⚙️ Installation & Setup

Follow these steps to run the Django portfolio on your local machine.

### 1. Install Python

Download and install Python 3.10 or later.

https://www.python.org/downloads/

On Windows, enable **Add Python to PATH** during installation.

### 2. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 3. Open the Project Folder

```bash
cd Parth-Django-Portfolio
```

### 4. Create a Virtual Environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Configure the `.env` file in the project root.

Keep the following setting during local development:

```env
DJANGO_DEBUG=True
```

Configure your secret key, allowed hosts, and other environment settings as required by the project.

### 7. Create Database Tables

```bash
python manage.py migrate
```

### 8. Load Sample Portfolio Data

```bash
python manage.py load_sample_data
```

To load your own resume:

```bash
python manage.py load_sample_data --resume path\to\resume.pdf
```

The command creates missing records without overwriting or deleting existing portfolio content.

### 9. Create Admin Account

```bash
python manage.py createsuperuser
```

Enter your username, email, and password.

### 10. Run the Development Server

```bash
python manage.py runserver
```

Open your browser:

**Portfolio Website:** http://127.0.0.1:8000/

**Admin Dashboard:** http://127.0.0.1:8000/admin/

## 📊 Admin Dashboard – Content Management

All portfolio content can be managed through the admin dashboard.

| Module | Functionality |
|---|---|
| Profile | Update name, title, photo, bio, and social links |
| Projects | Add, edit, delete, and publish projects |
| Skills | Manage technical skills and categories |
| Education | Manage academic details |
| Certifications | Add and update certifications |
| Experience | Manage professional experience |
| Contact Messages | View, search, filter, and manage messages |
| Resumes | Upload and replace your resume |

**Note:** Contact details remain hidden on the public website until the Show Contact Details option is enabled.

## 🧪 Run Tests & System Checks

Check the Django project:

```bash
python manage.py check
```

Create migrations when model changes require them:

```bash
python manage.py makemigrations
```

Apply database migrations:

```bash
python manage.py migrate
```

Run automated tests:

```bash
python manage.py test
```

## 💾 Database Backup & Restore

The portfolio uses SQLite as its database.

The database file is:

```text
db.sqlite3
```

### Create Database Backup (Windows)

```bash
mkdir db_backups
copy db.sqlite3 db_backups\db_backup.sqlite3
```

Also back up:
- `media/`
- `private_media/`

### Export Database Data

```bash
python manage.py dumpdata portfolio --indent 2 > backup.json
```

### Restore Database Data

```bash
python manage.py loaddata backup.json
```

## 🚀 Production Deployment

Before publishing the portfolio online:

1. Set `DJANGO_DEBUG=False`.
2. Generate a strong and private `DJANGO_SECRET_KEY`.
3. Configure `DJANGO_ALLOWED_HOSTS`.
4. Configure `DJANGO_CSRF_TRUSTED_ORIGINS`.
5. Change the default admin URL.
6. Enable HTTPS and secure cookies.
7. Run `python manage.py collectstatic`.
8. Configure production static and media file serving.
9. Never expose the `private_media/` directory.
10. Run the production security check:

```bash
python manage.py check --deploy
```

### Recommended Hosting

- PythonAnywhere
- Render
- Railway
- VPS with Nginx and Gunicorn

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| Styles are missing | Check static file configuration and `DJANGO_DEBUG` |
| DisallowedHost error | Add your domain to `DJANGO_ALLOWED_HOSTS` |
| Admin login lockout | Wait 15 minutes before retrying |
| Image upload failed | Use JPG, PNG, or WEBP files up to 3 MB |
| Resume upload failed | Use PDF, DOC, or DOCX files up to 5 MB |
| Database error | Run `python manage.py migrate` |

## 👨‍💻 Developer

**Parth Vora**

Master's Student in Information Technology

**Technical Interests:**
- Python Development
- Django Web Development
- Machine Learning
- Artificial Intelligence
- MERN Stack Development

**LinkedIn:** https://linkedin.com/in/parth-vora-861488327

## ⭐ Support

If you like this project, please give it a ⭐ on GitHub.

---

**Built with ❤️ using Python and Django.**
