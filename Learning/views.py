from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import NotFound

from .models import Course, Lesson
from .permissions import IsInstructor
from .serializers import (
    CourseListSerializer, CourseCreateSerializer, LessonSerializer,
    EnrollmentSerializer, CertificateSerializer,
)
from .services import (
    enroll_learner, complete_lesson, get_enrollment_progress,
    get_certificate_for_user, get_course_for_manager,
)


class CourseListView(APIView):
    def get(self, request):
        courses = Course.objects.filter(status="PUBLISHED").order_by("-created_at")

        search = request.query_params.get("search")
        if search:
            courses = courses.filter(title__icontains=search)

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(courses, request)
        s_instance = CourseListSerializer(page, many=True)
        return paginator.get_paginated_response(s_instance.data)


class CourseDetailView(APIView):
    def get(self, request, pk):
        course = get_object_or_404(Course, id=pk)

        # draft / archived courses are hidden unless you own it (or are admin)
        if course.status != "PUBLISHED":
            is_manager = request.user.is_superuser or course.instructor == request.user
            if not is_manager:
                raise NotFound("Course not found.")

        lessons = Lesson.objects.filter(course=course).order_by("sequence")
        data = CourseListSerializer(course).data
        data["lessons"] = LessonSerializer(lessons, many=True).data
        return Response(data)


class EnrollView(APIView):
    def post(self, request, pk):
        enrollment, created = enroll_learner(request.user, pk)
        s_instance = EnrollmentSerializer(enrollment)
        if created:
            return Response(s_instance.data, status=201)
        return Response(s_instance.data, status=200)


class CompleteLessonView(APIView):
    def post(self, request, pk):
        progress, created, certificate = complete_lesson(request.user, pk)

        data = {
            "message": "Lesson completed.",
            "lesson": progress.lesson.id,
            "completed_at": progress.completed_at,
            "certificate_reference": None,
        }
        if certificate:
            data["certificate_reference"] = certificate.reference

        if created:
            return Response(data, status=201)
        return Response(data, status=200)


class ProgressView(APIView):
    def get(self, request, pk):
        progress = get_enrollment_progress(request.user, pk)
        return Response(progress)


class CertificateView(APIView):
    def get(self, request, ref):
        certificate = get_certificate_for_user(request.user, ref)
        s_instance = CertificateSerializer(certificate)
        return Response(s_instance.data)


class InstructorCourseListCreateView(APIView):
    permission_classes = [IsInstructor]

    def get(self, request):
        if request.user.is_superuser:
            courses = Course.objects.all().order_by("-created_at")
        else:
            courses = Course.objects.filter(instructor=request.user).order_by("-created_at")
        s_instance = CourseListSerializer(courses, many=True)
        return Response(s_instance.data)

    def post(self, request):
        s_instance = CourseCreateSerializer(data=request.data)
        if s_instance.is_valid():
            s_instance.save(instructor=request.user, status="DRAFT")
            return Response(s_instance.data, status=201)
        return Response(s_instance.errors, status=400)


class InstructorCourseDetailView(APIView):
    permission_classes = [IsInstructor]

    def get(self, request, pk):
        course = get_course_for_manager(request.user, pk)
        return Response(CourseListSerializer(course).data)

    def put(self, request, pk):
        course = get_course_for_manager(request.user, pk)
        s_instance = CourseCreateSerializer(course, data=request.data, partial=True)
        if s_instance.is_valid():
            s_instance.save()
            return Response(s_instance.data)
        return Response(s_instance.errors, status=400)

    def delete(self, request, pk):
        course = get_course_for_manager(request.user, pk)
        course.delete()
        return Response({"message": "Course deleted."})


class InstructorLessonCreateView(APIView):
    permission_classes = [IsInstructor]

    def post(self, request, pk):
        course = get_course_for_manager(request.user, pk)
        s_instance = LessonSerializer(data=request.data, context={"course": course})
        if s_instance.is_valid():
            s_instance.save(course=course)
            return Response(s_instance.data, status=201)
        return Response(s_instance.errors, status=400)