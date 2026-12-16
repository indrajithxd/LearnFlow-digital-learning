from django.urls import path
from . import views

urlpatterns = [
    path("courses/", views.CourseListView.as_view()),
    path("courses/<int:pk>/", views.CourseDetailView.as_view()),
    path("courses/<int:pk>/enroll/", views.EnrollView.as_view()),
    path("lessons/<int:pk>/complete/", views.CompleteLessonView.as_view()),
    path("enrollments/<int:pk>/progress/", views.ProgressView.as_view()),
    path("certificates/<uuid:ref>/", views.CertificateView.as_view()),
    path("instructor/courses/", views.InstructorCourseListCreateView.as_view()),
    path("instructor/courses/<int:pk>/", views.InstructorCourseDetailView.as_view()),
    path("instructor/courses/<int:pk>/lessons/", views.InstructorLessonCreateView.as_view()),
]