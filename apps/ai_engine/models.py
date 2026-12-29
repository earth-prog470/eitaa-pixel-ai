import uuid

from django.conf import settings
from django.db import models


class GenerationJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        PROCESSING = "processing", "در حال پردازش"
        SUCCEEDED = "succeeded", "تکمیل‌شده"
        DEMO = "demo", "نسخهٔ نمایشی"
        FAILED = "failed", "ناموفق"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="image_generation_jobs",
    )
    model_id = models.CharField(max_length=100)
    operation = models.CharField(max_length=20)
    prompt = models.TextField(max_length=2_000)
    size = models.CharField(max_length=20, blank=True)
    quality = models.CharField(max_length=20, blank=True)
    output_count = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    error_code = models.CharField(max_length=64, blank=True)
    error_message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("owner", "-created_at")),
        ]

    def __str__(self):
        return f"{self.model_id}: {self.status}"


def generated_image_upload_to(instance, _filename):
    _ = _filename
    suffix = ".webp" if instance.mime_type == "image/webp" else (
        ".jpg" if instance.mime_type == "image/jpeg" else ".png"
    )
    return f"generated/{instance.job.owner_id}/{instance.id}{suffix}"


class GeneratedImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(
        GenerationJob,
        on_delete=models.CASCADE,
        related_name="outputs",
    )
    image = models.ImageField(upload_to=generated_image_upload_to)
    mime_type = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self):
        return f"Image output for {self.job_id}"
