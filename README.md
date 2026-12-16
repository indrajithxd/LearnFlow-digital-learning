# Digital Learning Course Platform

A backend REST API built using Python, Django, and Django REST Framework for managing online courses, lessons, learner enrollments, learning progress, and course completion certificates.

## Features

- Role-based access for Learners, Instructors, and Admins.
- Course creation and management by instructors.
- Course statuses: Draft, Published, and Archived.
- Learners can browse and search published courses.
- Ordered lessons with required and optional lesson support.
- Course enrollment with duplicate enrollment prevention.
- Lesson completion with sequential completion validation.
- Automatic learning progress calculation.
- Automatic certificate generation after completing all required lessons.
- Unique certificate references.
- Permission checks to prevent unauthorized access.
- Database constraints to protect data integrity.

## Technology Stack

- Python
- Django
- Django REST Framework
- SQLite
- Pytest
- Pytest-Django

## Project Structure

```text
LearnFlow/
├── config/
├── Learning/
│   ├── migrations/
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── manage.py
├── pytest.ini
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd LearnFlow
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install django djangorestframework pytest pytest-django
```

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create a superuser

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

The API will be available at:

`http://127.0.0.1:8000/`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/courses/` | List published courses |
| GET | `/api/courses/?search=Python` | Search published courses |
| GET | `/api/courses/{id}/` | Retrieve course details |
| POST | `/api/courses/{id}/enroll/` | Enroll in a course |
| POST | `/api/lessons/{id}/complete/` | Complete a lesson |
| GET | `/api/enrollments/{id}/progress/` | View enrollment progress |
| GET | `/api/certificates/{ref}/` | Retrieve a certificate |
| GET | `/api/instructor/courses/` | List instructor's courses |
| POST | `/api/instructor/courses/` | Create a course |
| GET | `/api/instructor/courses/{id}/` | Retrieve managed course |
| PUT | `/api/instructor/courses/{id}/` | Update managed course |
| DELETE | `/api/instructor/courses/{id}/` | Delete managed course |
| POST | `/api/instructor/courses/{id}/lessons/` | Create a lesson |

## Business Logic

Business logic is separated into `services.py` to keep API views organized.

Important service functions include:

- `enroll_learner()` – handles course enrollment and prevents duplicate enrollment records.
- `complete_lesson()` – validates enrollment and lesson order before recording completion.
- `calculate_progress()` – calculates progress using required lessons only.
- `issue_certificate_if_eligible()` – issues a certificate when all required lessons are completed.

## Database Design

The application contains five main models:

- Course
- Lesson
- Enrollment
- LessonProgress
- Certificate

Database constraints enforce unique lesson sequences within a course, unique learner-course enrollments, unique lesson completion records, and one certificate per enrollment.

## Automated Testing

The project uses Pytest and Pytest-Django with Django REST Framework's `APITestCase`.

Run all tests:

```bash
python -m pytest Learning/tests.py -v
```

The test suite covers course APIs, permissions, enrollment, lesson completion, progress calculation, certificate generation, and validation.

## Concurrency and Data Integrity

Database uniqueness constraints protect against duplicate enrollment, lesson progress, and certificate records.

The application uses `get_or_create()` for idempotent creation operations and database transactions for lesson completion.

The current development database is SQLite. Its concurrency behavior differs from databases such as PostgreSQL, particularly regarding row-level locking. Stronger concurrent-write guarantees should be validated against the production database.

## Authentication and Permissions

The API uses Django REST Framework authentication.

- Learners can enroll in published courses and access their own progress and certificates.
- Instructors can manage their own courses and lessons.
- Admin users can manage all courses and access certificates across learners.
