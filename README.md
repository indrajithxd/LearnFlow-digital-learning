# LearnFlow – Digital Learning Course Platform API

A backend API for an online course platform, built with Python, Django and Django REST Framework. Learners enroll in published courses, complete lessons in sequence, track progress, and earn a certificate when all required lessons are completed. Instructors manage their own courses and lessons. Admins manage everything.

There is no frontend. All interaction is through the REST API.

## Tech Stack

- Python 3
- Django
- Django REST Framework
- SQLite (local development)
- pytest and pytest-django
- HTTP Basic Authentication

## Features

- Roles: Learner, Instructor, Admin
- Course catalogue with search and pagination (published courses only)
- Ordered lessons with a unique sequence number per course
- Required and optional lessons
- One enrollment per learner per course
- Lessons can be completed only after all earlier required lessons are complete
- Progress percentage calculated on the server using required lessons only
- Certificate issued once when all required lessons are complete
- Object-level permissions: instructors manage only their own courses, and certificates are private to their owners

## Project Structure

```text
manage.py
pytest.ini
requirements.txt
config/              Django project settings and root urls
Learning/            The app
    models.py        Course, Lesson, Enrollment, LessonProgress, Certificate
    serializers.py   JSON conversion and input validation
    services.py      Business rules (enroll, complete lesson, progress, certificate)
    permissions.py   IsInstructor permission class
    views.py         API views
    urls.py          API routes
    migrations/      Database migrations
    tests.py         Automated tests
```

Views handle requests and responses. Business rules are implemented in `services.py`, making them easier to understand and test independently.

## Setup

Requires Python 3 and pip.

### 1. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create the database

```bash
python manage.py migrate
```

SQLite is used, so no separate database server or configuration is required. The database file `db.sqlite3` is created in the project root and is not committed to Git.

### 4. Create an admin account (optional)

```bash
python manage.py createsuperuser
```

Use local test details. Do not reuse a real password.

### 5. Run the server

```bash
python manage.py runserver
```

The API is available at:

`http://127.0.0.1:8000/api/`

The Django admin site is available at:

`http://127.0.0.1:8000/admin/`

## Creating Test Users

There is no registration endpoint. Create users through the Django shell or the admin site.

### Option A: Django shell

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User, Group

instructor_group, _ = Group.objects.get_or_create(name="Instructor")

instructor = User.objects.create_user(
    "instructor1",
    password="test12345"
)
instructor.groups.add(instructor_group)

User.objects.create_user("learner1", password="test12345")
User.objects.create_user("learner2", password="test12345")
```

### Option B: Admin site

1. Log in at `/admin/` using the superuser account.
2. Under Groups, create a group named exactly `Instructor`.
3. Under Users, create `instructor1` and add the user to the `Instructor` group.
4. Create `learner1` and `learner2` without the Instructor group.

These credentials are for local testing only.

## Running the Tests

From the project root:

```bash
python -m pytest -v
```

`pytest.ini` configures pytest to use the Django settings. Tests use a temporary test database and do not modify the local `db.sqlite3` database.

The current automated test suite contains **34 tests** covering:

- Course API: published course listing, search, course creation and instructor ownership permissions.
- Enrollment: published course enrollment, duplicate enrollment, draft course rejection and database uniqueness.
- Lesson completion: enrollment requirement, prerequisite enforcement, optional lessons and repeated completion.
- Progress: zero required lessons, mixed required and optional lessons, and full completion.
- Certificates: eligibility, automatic issuance, duplicate prevention and access restrictions.
- Permissions: instructor ownership and learner access to progress and certificates.
- Lesson validation: positive sequence numbers and unique sequence numbers within a course.

Additional scenarios, including some invalid inputs and authentication failures, have also been checked manually using Postman. They are not all included in the current automated test count.

## Authentication

Every API endpoint requires HTTP Basic Authentication.

Send the username and password with each request:

```bash
curl -u learner1:test12345 http://127.0.0.1:8000/api/courses/
```

A request without credentials or with incorrect credentials receives `401 Unauthorized`.

On Windows PowerShell, use `curl.exe` instead of `curl`, or use Postman or the VS Code REST Client. The JSON quoting in the examples below is intended for Bash.

## Roles and Permissions

| Role | How it is determined | Permissions |
|---|---|---|
| Learner | Any authenticated user who is not an instructor or admin | View published courses, enroll, complete lessons, view own progress and certificates |
| Instructor | Member of the Django group `Instructor` | Learner permissions, plus create, edit, delete and publish own courses and add lessons |
| Admin | Django superuser | Manage all courses and lessons, access certificates |

## API Contract

All routes are under `/api/`.

| Method | Route | Who | Purpose | Success |
|---|---|---|---|---|
| GET | `/courses/?search=&page=` | Authenticated user | List published courses with search and pagination | 200 |
| GET | `/courses/{id}/` | Authenticated user | Course detail with ordered lessons | 200 |
| POST | `/courses/{id}/enroll/` | Authenticated user | Enroll in a published course | 201 new, 200 existing |
| POST | `/lessons/{id}/complete/` | Enrolled learner | Complete an eligible lesson | 201 new, 200 existing |
| GET | `/enrollments/{id}/progress/` | Enrollment owner | View required-lesson progress | 200 |
| GET | `/certificates/{ref}/` | Certificate owner or admin | Retrieve a certificate | 200 |
| GET | `/instructor/courses/` | Instructor or admin | List own courses; admin sees all | 200 |
| POST | `/instructor/courses/` | Instructor or admin | Create a course (always Draft) | 201 |
| GET | `/instructor/courses/{id}/` | Course owner or admin | View a course | 200 |
| PUT | `/instructor/courses/{id}/` | Course owner or admin | Update a course, including publishing | 200 |
| DELETE | `/instructor/courses/{id}/` | Course owner or admin | Delete a course and its lessons | Verify actual response; typically 204 |
| POST | `/instructor/courses/{id}/lessons/` | Course owner or admin | Add a lesson to a course | 201 |

Common error responses include `400`, `401`, `403`, `404` and `405`, depending on the endpoint and request.

Draft and Archived courses are accessible only to their owner or an admin through the course detail endpoint. Learners cannot enroll in them.

## Sample Requests and Responses

The examples assume the server is running at `http://127.0.0.1:8000/` and use the sample users created earlier.

The walkthrough follows this order:

1. List courses.
2. Create a course.
3. Add four required lessons.
4. Publish the course.
5. Retrieve course details.
6. Enroll as a learner.
7. Complete lessons.
8. View progress.
9. Retrieve the certificate.

### 1. List and Search Published Courses

```bash
curl -u learner1:test12345 http://127.0.0.1:8000/api/courses/

curl -u learner1:test12345 "http://127.0.0.1:8000/api/courses/?search=Python"

curl -u learner1:test12345 "http://127.0.0.1:8000/api/courses/?page=2"
```

Search matches the course title. Results are paginated, with 10 courses per page, newest first.

**200 OK**

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "Python Programming",
      "description": "Learn Python from beginner to advanced.",
      "instructor": "instructor1",
      "status": "PUBLISHED",
      "created_at": "2026-12-17T10:00:00Z"
    }
  ]
}
```

### 2. Create a Course (Instructor)

```bash
curl -u instructor1:test12345 -X POST http://127.0.0.1:8000/api/instructor/courses/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Python Programming", "description": "Learn Python from beginner to advanced."}'
```

**201 Created**

```json
{
  "id": 1,
  "title": "Python Programming",
  "description": "Learn Python from beginner to advanced.",
  "status": "DRAFT",
  "created_at": "2026-12-17T10:00:00Z"
}
```

A new course is always created as `DRAFT`, regardless of the status supplied by the client. The instructor is assigned from the authenticated user.

### 3. Add Lessons to a Course (Instructor)

The instructor can add lessons to their own course. Each lesson has a unique sequence number within the course.

**Lesson 1**

```bash
curl -u instructor1:test12345 -X POST http://127.0.0.1:8000/api/instructor/courses/1/lessons/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Python Basics", "content": "Introduction to Python programming.", "sequence": 1, "is_required": true}'
```

**Lesson 2**

```bash
curl -u instructor1:test12345 -X POST http://127.0.0.1:8000/api/instructor/courses/1/lessons/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Variables and Data Types", "content": "Python variables and data types.", "sequence": 2, "is_required": true}'
```

**Lesson 3**

```bash
curl -u instructor1:test12345 -X POST http://127.0.0.1:8000/api/instructor/courses/1/lessons/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Control Flow", "content": "Conditions and loops.", "sequence": 3, "is_required": true}'
```

**Lesson 4**

```bash
curl -u instructor1:test12345 -X POST http://127.0.0.1:8000/api/instructor/courses/1/lessons/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Functions", "content": "Introduction to Python functions.", "sequence": 4, "is_required": true}'
```

**201 Created – example lesson response**

```json
{
  "id": 1,
  "title": "Python Basics",
  "content": "Introduction to Python programming.",
  "sequence": 1,
  "is_required": true
}
```

The sequence number must be at least 1 and unique within the course. `is_required` defaults to `true`.

### 4. Publish a Course (Instructor)

```bash
curl -u instructor1:test12345 -X PUT http://127.0.0.1:8000/api/instructor/courses/1/ \
  -H "Content-Type: application/json" \
  -d '{"status": "PUBLISHED"}'
```

**200 OK**

```json
{
  "id": 1,
  "title": "Python Programming",
  "description": "Learn Python from beginner to advanced.",
  "status": "PUBLISHED",
  "created_at": "2026-12-17T10:00:00Z"
}
```

Only the course owner or an admin can update a course. Valid statuses are `DRAFT`, `PUBLISHED` and `ARCHIVED`.

### 5. Retrieve Course Details

```bash
curl -u learner1:test12345 http://127.0.0.1:8000/api/courses/1/
```

**200 OK**

```json
{
  "id": 1,
  "title": "Python Programming",
  "description": "Learn Python from beginner to advanced.",
  "instructor": "instructor1",
  "status": "PUBLISHED",
  "created_at": "2026-12-17T10:00:00Z",
  "lessons": [
    {
      "id": 1,
      "title": "Python Basics",
      "content": "Introduction to Python programming.",
      "sequence": 1,
      "is_required": true
    },
    {
      "id": 2,
      "title": "Variables and Data Types",
      "content": "Python variables and data types.",
      "sequence": 2,
      "is_required": true
    },
    {
      "id": 3,
      "title": "Control Flow",
      "content": "Conditions and loops.",
      "sequence": 3,
      "is_required": true
    },
    {
      "id": 4,
      "title": "Functions",
      "content": "Introduction to Python functions.",
      "sequence": 4,
      "is_required": true
    }
  ]
}
```

Lessons are returned in sequence order. Draft and Archived courses return `404` to learners who are not the owner or an admin.

### 6. Enroll in a Published Course

```bash
curl -u learner1:test12345 -X POST http://127.0.0.1:8000/api/courses/1/enroll/
```

**201 Created**

```json
{
  "id": 1,
  "course": 1,
  "enrolled_at": "2026-12-17T10:30:00Z"
}
```

A repeated enrollment returns the existing enrollment with `200 OK` and does not create another record.

The enrollment `id` is used by the progress endpoint.

### 7. Complete Lessons

A learner must complete all earlier required lessons before completing a later lesson.

**Complete the first lesson**

```bash
curl -u learner1:test12345 -X POST http://127.0.0.1:8000/api/lessons/1/complete/
```

**201 Created**

```json
{
  "message": "Lesson completed successfully.",
  "lesson": 1,
  "completed_at": "2026-12-17T11:00:00Z",
  "certificate_reference": null
}
```

The same completion request can be made for lessons 2 and 3 after completing their prerequisites.

**Complete the final required lesson**

```bash
curl -u learner1:test12345 -X POST http://127.0.0.1:8000/api/lessons/4/complete/
```

**201 Created**

```json
{
  "message": "Lesson completed successfully.",
  "lesson": 4,
  "completed_at": "2026-12-17T11:30:00Z",
  "certificate_reference": "3f2b8c1e-5d4a-4e7b-9a1c-0b6d2f8e7a35"
}
```

The certificate reference is returned when the last required lesson is completed.

Repeating a completion request returns `200 OK` without creating duplicate progress records or certificates.

A lesson can only be completed if the learner is enrolled (`403` otherwise) and all earlier required lessons are complete (`400` otherwise).

### 8. View Learning Progress

```bash
curl -u learner1:test12345 http://127.0.0.1:8000/api/enrollments/1/progress/
```

**200 OK**

```json
{
  "total_required": 4,
  "completed_required": 2,
  "percentage": 50
}
```

Progress is calculated on the server using required lessons only. The client cannot supply the percentage.

A learner can only view their own enrollment progress. Accessing another learner's enrollment returns `404`.

### 9. Retrieve a Certificate

```bash
curl -u learner1:test12345 http://127.0.0.1:8000/api/certificates/3f2b8c1e-5d4a-4e7b-9a1c-0b6d2f8e7a35/
```

**200 OK**

```json
{
  "reference": "3f2b8c1e-5d4a-4e7b-9a1c-0b6d2f8e7a35",
  "learner": "learner1",
  "course": "Python Programming",
  "issued_at": "2026-12-17T11:30:00Z"
}
```

Only the certificate owner or an admin can retrieve a certificate. Another learner receives `404 Not Found`, so the existence of the certificate is not revealed.

The timestamps and UUIDs in these examples are illustrative. Actual values are generated by the application.

## Error Responses

The API uses standard HTTP status codes. Error response bodies can differ depending on whether the error is a field validation error or a business rule violation.

### 400 Bad Request – Duplicate lesson sequence

```json
{
  "sequence": [
    "This sequence number already exists in this course."
  ]
}
```

### 400 Bad Request – Empty title

```json
{
  "title": [
    "This field may not be blank."
  ]
}
```

### 400 Bad Request – Earlier required lessons not completed

```json
[
  "Complete the earlier required lessons first."
]
```

### 401 Unauthorized – Missing or incorrect credentials

```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 403 Forbidden – Not enrolled

```json
{
  "detail": "You are not enrolled in this course."
}
```

### 403 Forbidden – Instructor accessing another instructor's course

```json
{
  "detail": "You can only manage your own courses."
}
```

### 404 Not Found – Inaccessible resource

```json
{
  "detail": "Not found."
}
```

The exact message can vary depending on the endpoint and the reason the resource is inaccessible.

## HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request or repeated request returning an existing record |
| 201 | Resource successfully created |
| 204 | Successful deletion, if returned by the DELETE view |
| 400 | Invalid input or business rule violation |
| 401 | Authentication required or credentials invalid |
| 403 | Authenticated user does not have permission |
| 404 | Resource not found or not accessible to this user |
| 405 | HTTP method not allowed |

## Data Model

| Model | Purpose | Key constraints |
|---|---|---|
| Course | Title, description, instructor, status and created_at | Status index; instructor protected from deletion while owning courses |
| Lesson | Belongs to a course; title, content, sequence and is_required | Unique `(course, sequence)` |
| Enrollment | Links a learner to a course; enrolled_at | Unique `(learner, course)` |
| LessonProgress | Records completed lessons; completed_at | Unique `(enrollment, lesson)` |
| Certificate | One certificate per enrollment with UUID reference and issued_at | One-to-one with Enrollment; unique reference |

Courses and lessons are shared. Each learner's progress and certificate are associated with their enrollment.

## Business Rules

- Only `PUBLISHED` courses are visible and enrollable by learners.
- A lesson can be completed only if the learner is enrolled and every earlier required lesson is complete.
- Progress is calculated as completed required lessons divided by total required lessons, multiplied by 100.
- Optional lessons do not affect progress.
- A certificate is issued when all required lessons are complete, and only once per enrollment.

## Design Assumptions

- Roles use Django's built-in `User` and `Group` models. Members of the `Instructor` group are instructors, and superusers act as admins.
- HTTP Basic Authentication is used to keep the focus on the business rules.
- Draft and Archived courses return `404` to learners who are not the owner or an admin.
- Repeated enrollment and lesson completion are idempotent: the existing record is returned instead of creating a duplicate.
- Optional lessons do not block later lessons.
- A course with zero required lessons reports `0%` progress and does not issue a certificate.
- Another learner's certificate or enrollment returns `404` instead of `403`, so its existence is not revealed.
- A new course is always created as `DRAFT`. The instructor can change its status through the update endpoint.
- Lessons are added through `POST /api/instructor/courses/{id}/lessons/`.

## Concurrency Design Note

Duplicate prevention is implemented using database constraints and application-level operations.

1. **Database constraints:** Unique constraints on `(learner, course)` and `(enrollment, lesson)`, and a one-to-one relationship for certificates, prevent duplicate records from being stored.
2. **`get_or_create()`:** Enrollment, lesson progress and certificate creation use `get_or_create()` to return existing records when they already exist.
3. **Transactions:** Lesson completion and certificate generation are performed inside a `transaction.atomic()` block so that related database changes are grouped together.
4. **Enrollment locking:** Lesson completion uses `select_for_update()` on the enrollment to help serialize completion requests for the same enrollment on databases that support row-level locking.

### Testing the Duplicate Strategy

The current automated tests verify database uniqueness constraints and repeated sequential requests. They do not currently perform a true multi-threaded concurrent request test.

SQLite does not provide the same row-level locking behavior as PostgreSQL, and concurrent writes may result in database locking errors. Therefore, the current implementation should not be described as fully concurrency-safe under simultaneous requests.

For production, PostgreSQL is recommended, together with concurrency testing using Django's `TransactionTestCase` and multiple simultaneous requests.

## Known Limitations

- HTTP Basic Authentication is used. There is no JWT or token login, registration endpoint or password reset.
- No request throttling or audit logging.
- Error response bodies are not fully standardized. Field validation errors and business rule errors can have different structures.
- Progress calculation performs queries for required lessons individually. This is acceptable for a small assessment project but could be optimized for larger courses.
- Adding a new required lesson to an existing course changes the progress calculation for already enrolled learners. Existing certificates are not revoked.
- Archiving a course does not prevent already enrolled learners from continuing it.
- SQLite is used for local development and testing. PostgreSQL is recommended for production workloads requiring stronger concurrency support.
- The concurrent duplicate-request scenario is not covered by a multi-threaded automated test.