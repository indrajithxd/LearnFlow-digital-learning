from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import Course, Lesson, Enrollment, LessonProgress, Certificate


def enroll_learner(user, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        status="PUBLISHED"
    )

    enrollment, created = Enrollment.objects.get_or_create(
        learner=user,
        course=course
    )

    return enrollment, created


def calculate_progress(enrollment):
    required_lessons = Lesson.objects.filter(course=enrollment.course, is_required=True)
    total = required_lessons.count()

    completed = 0
    for lesson in required_lessons:
        if LessonProgress.objects.filter(enrollment=enrollment, lesson=lesson).exists():
            completed += 1

    if total == 0:
        percentage = 0
    else:
        percentage = round(completed / total * 100)

    return {
        "total_required": total,
        "completed_required": completed,
        "percentage": percentage,
    }


def issue_certificate_if_eligible(enrollment):
    progress = calculate_progress(enrollment)

    if progress["total_required"] == 0:
        return None

    if progress["completed_required"] < progress["total_required"]:
        return None

    certificate, created = Certificate.objects.get_or_create(
        enrollment=enrollment
    )

    return certificate


def complete_lesson(user, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)

    with transaction.atomic():

        enrollment = Enrollment.objects.select_for_update().filter(
            learner=user,
            course=lesson.course
        ).first()

        if not enrollment:
            raise PermissionDenied(
                "You are not enrolled in this course."
            )

        required_lessons = Lesson.objects.filter(
            course=lesson.course,
            is_required=True
        )

        for other in required_lessons:
            if other.sequence < lesson.sequence:
                done = LessonProgress.objects.filter(
                    enrollment=enrollment,
                    lesson=other
                ).exists()

                if not done:
                    raise ValidationError(
                        "Complete the earlier required lessons first."
                    )

        progress, created = LessonProgress.objects.get_or_create(
            enrollment=enrollment,
            lesson=lesson
        )

        certificate = issue_certificate_if_eligible(enrollment)

    return progress, created, certificate


def get_enrollment_progress(user, enrollment_id):
    enrollment = get_object_or_404(Enrollment, id=enrollment_id, learner=user)
    return calculate_progress(enrollment)


def get_certificate_for_user(user, reference):
    certificate = get_object_or_404(Certificate, reference=reference)

    if certificate.enrollment.learner != user and not user.is_superuser:
        raise NotFound("Certificate not found.")

    return certificate

def get_course_for_manager(user, course_id):
    course = get_object_or_404(Course, id=course_id)
    if not user.is_superuser and course.instructor != user:
        raise PermissionDenied("You can only manage your own courses.")
    return course