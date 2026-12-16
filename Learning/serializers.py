from rest_framework import serializers

from .models import Course, Lesson, Enrollment, Certificate


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["id", "title", "content", "sequence", "is_required"]

    def validate_sequence(self, value):
        if value < 1:
            raise serializers.ValidationError("Sequence must be 1 or more.")

        course = self.context["course"]
        if Lesson.objects.filter(course=course, sequence=value).exists():
            raise serializers.ValidationError("This sequence number already exists in this course.")
        return value


class CourseListSerializer(serializers.ModelSerializer):
    instructor = serializers.CharField(source="instructor.username", read_only=True)

    class Meta:
        model = Course
        fields = ["id", "title", "description", "instructor", "status", "created_at"]


class CourseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "title", "description", "status", "created_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = ["id", "course", "enrolled_at"]


class CertificateSerializer(serializers.ModelSerializer):
    learner = serializers.CharField(source="enrollment.learner.username")
    course = serializers.CharField(source="enrollment.course.title")

    class Meta:
        model = Certificate
        fields = ["reference", "learner", "course", "issued_at"]