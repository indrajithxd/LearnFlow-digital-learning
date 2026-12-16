from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import Course, Lesson, Enrollment, LessonProgress, Certificate


def enroll_learner(user, course_id):
    # only published courses can be enrolled in
    course = get_object_or_404(Course, id=course_id, status="PUBLISHED")

    enrollment = Enrollment.objects.filter(learner=user, course=course).first()
    if enrollment:
        return enrollment, False          

    enrollment = Enrollment.objects.create(learner=user, course=course)
    return enrollment, True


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

    certificate = Certificate.objects.filter(enrollment=enrollment).first()
    if certificate:
        return certificate              
    return Certificate.objects.create(enrollment=enrollment)


def complete_lesson(user, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)

    enrollment = Enrollment.objects.filter(learner=user, course=lesson.course).first()
    if not enrollment:
        raise PermissionDenied("You are not enrolled in this course.")

    required_lessons = Lesson.objects.filter(course=lesson.course, is_required=True)
    for other in required_lessons:
        if other.sequence < lesson.sequence:
            done = LessonProgress.objects.filter(enrollment=enrollment, lesson=other).exists()
            if not done:
                raise ValidationError("Complete the earlier required lessons first.")

    with transaction.atomic():
        created = False
        progress = LessonProgress.objects.filter(enrollment=enrollment, lesson=lesson).first()
        if not progress:
            progress = LessonProgress.objects.create(enrollment=enrollment, lesson=lesson)
            created = True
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