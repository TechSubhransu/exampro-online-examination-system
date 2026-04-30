# ExamPro — Online Examination System

A full-featured Django-based **Online Examination System** with webcam proctoring, role-based dashboards (Student, Trainer, Admin), and email notifications.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- MySQL (optional — SQLite used by default)
- pip

### Setup

```bash
# 1. Navigate to the project directory
cd Tech_Stack

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment config
copy .env.example .env       # Windows
# cp .env.example .env       # Mac/Linux
# Edit .env with your settings

# 5. Run migrations
python manage.py makemigrations accounts batches exams proctoring notifications
python manage.py migrate

# 6. Create superuser (Admin)
python manage.py createsuperuser

# 7. (Optional) Load seed data
python manage.py loaddata fixtures/seed_data.json

# 8. Run the development server
python manage.py runserver
```

### Access
- **App**: http://127.0.0.1:8000/
- **Django Admin**: http://127.0.0.1:8000/admin/

---

## 👤 Roles

| Role | Registration | Access |
|------|-------------|--------|
| **Student** | Self-register (email/phone) | Exams, results, batch management |
| **Trainer** | Self-register → awaits admin approval | Create exams, manage batches, view results |
| **Admin** | Created via `createsuperuser` | Approve trainers, system overview |

---

## 📋 Key Features

- **Authentication**: Email/phone login, OTP verification, forgot/reset/change password
- **Exam Management**: Create exams with MCQ questions, timed exams, auto-submit
- **Proctoring**: Webcam monitoring, tab-switch & window-blur detection, 3-warning auto-submit
- **Batch System**: Student-batch membership, batch change requests with trainer approval
- **Results**: Auto-grading, ranking, pass/fail, results email to students
- **Notifications**: SMTP email for approvals, malpractice alerts, results
- **Dashboards**: Role-specific views with statistics and management tools

---

## 🗂 Project Structure

```
Tech_Stack/
├── manage.py
├── requirements.txt
├── exam_system/          # Settings, URLs
├── accounts/             # Auth, users, profiles
├── batches/              # Batches, memberships
├── exams/                # Exams, questions, results
├── proctoring/           # Warnings, malpractice
├── dashboard/            # Role-based dashboards
├── notifications/        # Email utils, logs
├── templates/            # Django HTML templates
├── static/               # CSS, JS
│   ├── css/style.css
│   └── js/
│       ├── proctoring.js
│       └── exam_timer.js
└── fixtures/             # Seed data
```

---

## 🔧 Email Configuration

By default, emails print to the console. For SMTP:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

---

## 🗄 MySQL Configuration

To use MySQL instead of SQLite:

```env
DB_ENGINE=django.db.backends.mysql
DB_NAME=exam_system_db
DB_USER=root
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=3306
```
# exampro-online-examination-system
Secure Online Examination System with Proctoring, Auto Evaluation, Ranking &amp; Role-Based Access (Django)
7197ac5d89db0dd0aac711f28f01217e91de778c
