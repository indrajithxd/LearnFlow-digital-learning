
from django.contrib.auth.models import User, Group
from rest_framework.test import APITestCase
from rest_framework import status

from .models import Course, Enrollment, Lesson, LessonProgress, Certificate
from django.db import IntegrityError, transaction
from .services import calculate_progress


class CourseAPITests(APITestCase):

    def setUp(self):
        # Create user groups
        self.learner_group = Group.objects.create(name="Learner")
        self.instructor_group = Group.objects.create(name="Instructor")

        # Create users
        self.learner = User.objects.create_user(
            username="testlearner",
            password="test123"
        )
        self.learner.groups.add(self.learner_group)

        self.instructor = User.objects.create_user(
            username="testinstructor",
            password="test123"
        )
        self.instructor.groups.add(self.instructor_group)

        self.other_instructor = User.objects.create_user(
            username="otherinstructor",
            password="test123"
        )
        self.other_instructor.groups.add(self.instructor_group)

        # Create courses
        self.published_course = Course.objects.create(
            title="Python Basics",
            description="Learn Python",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.draft_course = Course.objects.create(
            title="Django Advanced",
            description="Learn Django",
            instructor=self.instructor,
            status="DRAFT"
        )

    def test_learner_sees_only_published_courses(self):
        self.client.force_authenticate(user=self.learner)

        response = self.client.get("/api/courses/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        course_ids = [
            course["id"] for course in response.data["results"]
        ]

        self.assertIn(self.published_course.id, course_ids)
        self.assertNotIn(self.draft_course.id, course_ids)

    def test_course_search(self):
        self.client.force_authenticate(user=self.learner)

        response = self.client.get(
            "/api/courses/",
            {"search": "Python"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["title"],
            "Python Basics"
        )

    def test_learner_cannot_view_draft_course(self):
        self.client.force_authenticate(user=self.learner)

        response = self.client.get(
            f"/api/courses/{self.draft_course.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_instructor_can_view_own_draft_course(self):
        self.client.force_authenticate(user=self.instructor)

        response = self.client.get(
            f"/api/courses/{self.draft_course.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_learner_cannot_create_course(self):
        self.client.force_authenticate(user=self.learner)

        response = self.client.post(
            "/api/instructor/courses/",
            {
                "title": "Unauthorized Course",
                "description": "Should not be created"
            }
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_instructor_can_create_course(self):
        self.client.force_authenticate(user=self.instructor)

        response = self.client.post(
            "/api/instructor/courses/",
            {
                "title": "New Test Course",
                "description": "Created by instructor"
            }
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "DRAFT")

        course = Course.objects.get(id=response.data["id"])
        self.assertEqual(course.instructor, self.instructor)

    def test_instructor_cannot_modify_another_instructors_course(self):
        self.client.force_authenticate(user=self.other_instructor)

        response = self.client.put(
            f"/api/instructor/courses/{self.published_course.id}/",
            {"title": "Unauthorized Update"}
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)






class EnrollmentAPITests(APITestCase):

    def setUp(self):
        self.learner = User.objects.create_user(
            username="enrolllearner",
            password="test123"
        )

        self.instructor = User.objects.create_user(
            username="enrollinstructor",
            password="test123"
        )

        self.published_course = Course.objects.create(
            title="Python Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.draft_course = Course.objects.create(
            title="Draft Course",
            instructor=self.instructor,
            status="DRAFT"
        )

        self.client.force_authenticate(user=self.learner)

    def test_learner_can_enroll_in_published_course(self):
        response = self.client.post(
            f"/api/courses/{self.published_course.id}/enroll/"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_duplicate_enrollment_returns_existing_enrollment(self):
        first_response = self.client.post(
            f"/api/courses/{self.published_course.id}/enroll/"
        )

        second_response = self.client.post(
            f"/api/courses/{self.published_course.id}/enroll/"
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(
            first_response.data["id"],
            second_response.data["id"]
        )

    def test_learner_cannot_enroll_in_draft_course(self):
        response = self.client.post(
            f"/api/courses/{self.draft_course.id}/enroll/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enrollment_is_unique_per_learner_and_course(self):
        Enrollment.objects.create(
            learner=self.learner,
            course=self.published_course
        )


        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(
                    learner=self.learner,
                    course=self.published_course
                )

    def test_learner_cannot_enroll_in_nonexistent_course(self):
        response = self.client.post("/api/courses/9999/enroll/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Enrollment.objects.count(), 0)

class LessonCompletionAPITests(APITestCase):

    def setUp(self):
        self.learner = User.objects.create_user(
            username="lessonlearner",
            password="test123"
        )

        self.instructor = User.objects.create_user(
            username="lessoninstructor",
            password="test123"
        )

        self.course = Course.objects.create(
            title="Django Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.lesson1 = Lesson.objects.create(
            course=self.course,
            title="Introduction",
            sequence=1,
            is_required=True
        )

        self.lesson2 = Lesson.objects.create(
            course=self.course,
            title="Advanced Django",
            sequence=2,
            is_required=True
        )

        self.optional_lesson = Lesson.objects.create(
            course=self.course,
            title="Bonus Lesson",
            sequence=3,
            is_required=False
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course
        )

        self.client.force_authenticate(user=self.learner)

    def test_learner_can_complete_lesson(self):
        response = self.client.post(
            f"/api/lessons/{self.lesson1.id}/complete/"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(LessonProgress.objects.count(), 1)

    def test_non_enrolled_learner_cannot_complete_lesson(self):
        other_learner = User.objects.create_user(
            username="otherlearner",
            password="test123"
        )

        self.client.force_authenticate(user=other_learner)

        response = self.client.post(
            f"/api/lessons/{self.lesson1.id}/complete/"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_later_lesson_cannot_be_completed_first(self):
        response = self.client.post(
            f"/api/lessons/{self.lesson2.id}/complete/"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_repeated_completion_does_not_create_duplicate(self):
        first_response = self.client.post(
            f"/api/lessons/{self.lesson1.id}/complete/"
        )

        second_response = self.client.post(
            f"/api/lessons/{self.lesson1.id}/complete/"
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)
        self.assertEqual(LessonProgress.objects.count(), 1)

    def test_optional_lesson_can_be_completed(self):
        # Complete the first two required lessons
        self.client.post(
            f"/api/lessons/{self.lesson1.id}/complete/"
        )

        self.client.post(
            f"/api/lessons/{self.lesson2.id}/complete/"
        )

        response = self.client.post(
            f"/api/lessons/{self.optional_lesson.id}/complete/"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(LessonProgress.objects.count(), 3)

class ProgressCalculationTests(APITestCase):

    def setUp(self):
        self.learner = User.objects.create_user(
            username="progresslearner",
            password="test123"
        )

        self.instructor = User.objects.create_user(
            username="progressinstructor",
            password="test123"
        )

        self.course = Course.objects.create(
            title="Python Progress Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.lesson1 = Lesson.objects.create(
            course=self.course,
            title="Python Basics",
            sequence=1,
            is_required=True
        )

        self.lesson2 = Lesson.objects.create(
            course=self.course,
            title="Python Loops",
            sequence=2,
            is_required=True
        )

        self.optional_lesson = Lesson.objects.create(
            course=self.course,
            title="Bonus",
            sequence=3,
            is_required=False
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course
        )

    def test_initial_progress_is_zero(self):
        progress = calculate_progress(self.enrollment)

        self.assertEqual(progress["total_required"], 2)
        self.assertEqual(progress["completed_required"], 0)
        self.assertEqual(progress["percentage"], 0)

    def test_progress_is_fifty_percent_after_one_lesson(self):
        LessonProgress.objects.create(
            enrollment=self.enrollment,
            lesson=self.lesson1
        )

        progress = calculate_progress(self.enrollment)

        self.assertEqual(progress["completed_required"], 1)
        self.assertEqual(progress["percentage"], 50)

    def test_progress_is_one_hundred_percent_after_all_required_lessons(self):
        LessonProgress.objects.create(
            enrollment=self.enrollment,
            lesson=self.lesson1
        )

        LessonProgress.objects.create(
            enrollment=self.enrollment,
            lesson=self.lesson2
        )

        progress = calculate_progress(self.enrollment)

        self.assertEqual(progress["completed_required"], 2)
        self.assertEqual(progress["percentage"], 100)

    def test_optional_lesson_does_not_affect_progress(self):
        LessonProgress.objects.create(
            enrollment=self.enrollment,
            lesson=self.optional_lesson
        )

        progress = calculate_progress(self.enrollment)

        self.assertEqual(progress["total_required"], 2)
        self.assertEqual(progress["completed_required"], 0)
        self.assertEqual(progress["percentage"], 0)

    def test_course_without_required_lessons_has_zero_progress(self):
        Lesson.objects.filter(course=self.course).update(is_required=False)

        progress = calculate_progress(self.enrollment)

        self.assertEqual(progress["total_required"], 0)
        self.assertEqual(progress["percentage"], 0)
class CertificateGenerationTests(APITestCase):

    def setUp(self):
        self.learner = User.objects.create_user(
            username="certificatelearner",
            password="test123"
        )
        self.instructor = User.objects.create_user(
            username="certificateinstructor",
            password="test123"
        )

        self.course = Course.objects.create(
            title="Certificate Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.lesson1 = Lesson.objects.create(
            course=self.course,
            title="Python Basics",
            sequence=1,
            is_required=True
        )

        self.lesson2 = Lesson.objects.create(
            course=self.course,
            title="Python Advanced",
            sequence=2,
            is_required=True
        )

        self.optional_lesson = Lesson.objects.create(
            course=self.course,
            title="Bonus Lesson",
            sequence=3,
            is_required=False
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course
        )

        self.client.force_authenticate(user=self.learner)

    def test_certificate_not_generated_before_all_required_lessons(self):
        self.client.post(f"/api/lessons/{self.lesson1.id}/complete/")

        self.assertEqual(Certificate.objects.count(), 0)

    def test_certificate_generated_after_all_required_lessons(self):
        self.client.post(f"/api/lessons/{self.lesson1.id}/complete/")
        response = self.client.post(
            f"/api/lessons/{self.lesson2.id}/complete/"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Certificate.objects.count(), 1)
        self.assertIsNotNone(response.data["certificate_reference"])

    def test_repeated_completion_does_not_create_duplicate_certificate(self):
        self.client.post(f"/api/lessons/{self.lesson1.id}/complete/")
        self.client.post(f"/api/lessons/{self.lesson2.id}/complete/")

        first_certificate = Certificate.objects.get(
            enrollment=self.enrollment
        )

        self.client.post(f"/api/lessons/{self.lesson2.id}/complete/")

        second_certificate = Certificate.objects.get(
            enrollment=self.enrollment
        )

        self.assertEqual(Certificate.objects.count(), 1)
        self.assertEqual(
            first_certificate.reference,
            second_certificate.reference
        )

    def test_optional_lesson_does_not_block_certificate(self):
        self.client.post(f"/api/lessons/{self.lesson1.id}/complete/")
        response = self.client.post(
            f"/api/lessons/{self.lesson2.id}/complete/"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Certificate.objects.count(), 1)

class CertificateAccessTests(APITestCase):

    def setUp(self):
        self.learner1 = User.objects.create_user(
            username="certlearner1",
            password="test123"
        )

        self.learner2 = User.objects.create_user(
            username="certlearner2",
            password="test123"
        )

        self.admin = User.objects.create_superuser(
            username="certadmin",
            password="test123",
            email="admin@example.com"
        )

        self.instructor = User.objects.create_user(
            username="certinstructor",
            password="test123"
        )

        self.course = Course.objects.create(
            title="Certificate Access Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner1,
            course=self.course
        )

        self.certificate = Certificate.objects.create(
            enrollment=self.enrollment
        )

        self.url = f"/api/certificates/{self.certificate.reference}/"

    def test_learner_can_access_own_certificate(self):
        self.client.force_authenticate(user=self.learner1)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_other_learner_cannot_access_certificate(self):
        self.client.force_authenticate(user=self.learner2)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_admin_can_access_another_learners_certificate(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

class LessonValidationTests(APITestCase):

    def setUp(self):
        group = Group.objects.create(name="Instructor")

        self.instructor = User.objects.create_user(
            username="validationinstructor",
            password="test123"
        )
        self.instructor.groups.add(group)

        self.course = Course.objects.create(
            title="Validation Course",
            instructor=self.instructor,
            status="DRAFT"
        )

        Lesson.objects.create(
            course=self.course,
            title="Existing Lesson",
            sequence=1
        )

        self.client.force_authenticate(user=self.instructor)

        self.url = f"/api/instructor/courses/{self.course.id}/lessons/"

    def test_sequence_zero_is_rejected(self):
        response = self.client.post(self.url, {
            "title": "Invalid Lesson",
            "content": "Test",
            "sequence": 0,
            "is_required": True
        })

        self.assertEqual(response.status_code, 400)

    def test_duplicate_sequence_is_rejected(self):
        response = self.client.post(self.url, {
            "title": "Duplicate Lesson",
            "content": "Test",
            "sequence": 1,
            "is_required": True
        })

        self.assertEqual(response.status_code, 400)

    def test_valid_sequence_is_accepted(self):
        response = self.client.post(self.url, {
            "title": "New Lesson",
            "content": "Test",
            "sequence": 2,
            "is_required": True
        })

        self.assertEqual(response.status_code, 201)

class ProgressAPIAccessTests(APITestCase):

    def setUp(self):
        self.learner1 = User.objects.create_user(
            username="progressapi1",
            password="test123"
        )

        self.learner2 = User.objects.create_user(
            username="progressapi2",
            password="test123"
        )

        self.instructor = User.objects.create_user(
            username="progressapiinstructor",
            password="test123"
        )

        self.course = Course.objects.create(
            title="Progress API Course",
            instructor=self.instructor,
            status="PUBLISHED"
        )

        self.enrollment = Enrollment.objects.create(
            learner=self.learner1,
            course=self.course
        )

        self.url = f"/api/enrollments/{self.enrollment.id}/progress/"

    def test_learner_can_access_own_progress(self):
        self.client.force_authenticate(user=self.learner1)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["percentage"], 0)

    def test_other_learner_cannot_access_progress(self):
        self.client.force_authenticate(user=self.learner2)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)