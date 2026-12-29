from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import DatabaseError, transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from apps.ai_engine.catalog import DEFAULT_MODEL_ID, get_enabled_models, get_model
from apps.ai_engine.exceptions import (
    AIEngineError,
    InvalidGenerationInput,
    MissingProviderAPIKey,
    ModelUnavailableError,
    ProviderAccountError,
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from apps.ai_engine.models import GeneratedImage, GenerationJob
from apps.ai_engine.services import GenerationService
from apps.studio.forms import ImageGenerationForm


def home(request):
    return render(request, "studio/home.html")


def _studio_context(
    request,
    form=None,
    *,
    error_message="",
    status_code=200,
):
    selected_model_id = (
        form["model_id"].value()
        if form is not None and form.is_bound
        else DEFAULT_MODEL_ID
    )
    try:
        selected_model = get_model(selected_model_id)
    except InvalidGenerationInput:
        selected_model = next(iter(get_enabled_models()), None)

    history = []
    if request.user.is_authenticated:
        history = list(
            GenerationJob.objects.filter(owner=request.user)
            .prefetch_related("outputs")
            .order_by("-created_at")[:10]
        )
    return render(
        request,
        "studio/generate.html",
        {
            "form": form or ImageGenerationForm(),
            "models": get_enabled_models(),
            "selected_model": selected_model,
            "default_model_id": DEFAULT_MODEL_ID,
            "model_options": {
                model.model_id: {
                    "sizes": model.sizes,
                    "qualities": model.qualities,
                }
                for model in get_enabled_models()
            },
            "history": history,
            "error_message": error_message,
        },
        status=status_code,
    )


@require_GET
def studio_dashboard(request):
    return _studio_context(request)


def _localized_error(error):
    if isinstance(error, InvalidGenerationInput):
        return "اطلاعات واردشده معتبر نیست؛ مدل، گزینه‌ها و تصویر ورودی را بررسی کنید."
    if isinstance(error, MissingProviderAPIKey):
        return "کلید AvalAI در تنظیمات سرور ثبت نشده است."
    if isinstance(error, ProviderConfigurationError):
        return "تنظیمات سرویس تصویر کامل نیست."
    if isinstance(error, ProviderTimeoutError):
        return "پاسخ سرویس تصویر به‌موقع دریافت نشد؛ وضعیت درخواست نامشخص است."
    if isinstance(error, ProviderRateLimitError):
        return "محدودیت درخواست سرویس اعمال شده است؛ کمی بعد دوباره تلاش کنید."
    if isinstance(error, ProviderAccountError):
        return "اعتبار یا دسترسی مالی حساب سرویس کافی نیست."
    if isinstance(error, ProviderAuthenticationError):
        return "دسترسی سرور به AvalAI تأیید نشد؛ تنظیمات کلید را بررسی کنید."
    if isinstance(error, ModelUnavailableError):
        return "این مدل برای حساب AvalAI شما در دسترس نیست."
    if isinstance(error, AIEngineError):
        return "تولید تصویر انجام نشد؛ تنظیمات مدل یا سرویس را بررسی کنید."
    return "ذخیرهٔ تصویر انجام نشد؛ فضای ذخیره‌سازی سرور را بررسی کنید."


def _http_status_for_error(error):
    if isinstance(error, InvalidGenerationInput):
        return 400
    if isinstance(error, ProviderRateLimitError):
        return 429
    if isinstance(error, ProviderAccountError):
        return 402
    if isinstance(error, ProviderTimeoutError):
        return 504
    if isinstance(error, ModelUnavailableError):
        return 422
    if isinstance(error, ProviderConfigurationError):
        return 503
    return 502


def _mark_job_failed(job, *, error_code="", error_message=""):
    job.status = GenerationJob.Status.FAILED
    job.error_code = error_code[:64]
    job.error_message = error_message[:500]
    job.save(
        update_fields=(
            "status",
            "error_code",
            "error_message",
            "updated_at",
        )
    )


@login_required
@require_POST
def generate_image(request, operation):
    post_data = request.POST.copy()
    post_data["operation"] = operation
    form = ImageGenerationForm(post_data, request.FILES)
    if not form.is_valid():
        return _studio_context(
            request,
            form,
            error_message="فرم دارای خطاست؛ موارد مشخص‌شده را اصلاح کنید.",
            status_code=400,
        )

    rate_key = f"image-generation:{request.user.pk}"
    if not cache.add(rate_key, "1", timeout=60):
        return _studio_context(
            request,
            form,
            error_message="در هر دقیقه فقط یک درخواست تصویر مجاز است.",
            status_code=429,
        )

    values = form.cleaned_data
    job = GenerationJob.objects.create(
        owner=request.user,
        model_id=values["model_id"],
        operation=operation,
        prompt=values["prompt"].strip(),
        size=values["size"],
        quality=values["quality"],
        output_count=int(values["output_count"]),
        status=GenerationJob.Status.PENDING,
    )

    def update_status(status):
        job.status = status.value
        job.save(update_fields=("status", "updated_at"))

    try:
        service = GenerationService()
        if operation == "image-to-image":
            result = service.image_to_image(
                values["prompt"],
                values["source_image"],
                model_id=values["model_id"],
                size=values["size"],
                quality=values["quality"],
                output_count=int(values["output_count"]),
                on_status_change=update_status,
            )
        else:
            result = service.text_to_image(
                values["prompt"],
                model_id=values["model_id"],
                size=values["size"],
                quality=values["quality"],
                output_count=int(values["output_count"]),
                on_status_change=update_status,
            )

        if result.status.value == GenerationJob.Status.SUCCEEDED:
            saved_names = []
            try:
                with transaction.atomic():
                    for image_data in result.images:
                        output = GeneratedImage(
                            job=job,
                            mime_type=image_data.image_mime_type,
                        )
                        extension = {
                            "image/jpeg": "jpg",
                            "image/png": "png",
                            "image/webp": "webp",
                        }[image_data.image_mime_type]
                        saved_names.append(
                            f"generated/{job.owner_id}/{output.pk}.{extension}"
                        )
                        output.image.save(
                            f"output.{extension}",
                            ContentFile(image_data.image_bytes),
                            save=True,
                        )
            except (OSError, DatabaseError):
                for name in saved_names:
                    default_storage.delete(name)
                _mark_job_failed(
                    job,
                    error_code="output_storage_error",
                    error_message="ذخیرهٔ تصویر خروجی در فضای رسانه انجام نشد.",
                )
                return _studio_context(
                    request,
                    form,
                    error_message="ذخیرهٔ تصویر خروجی انجام نشد.",
                    status_code=500,
                )
        elif result.status.value == GenerationJob.Status.DEMO:
            job.error_message = result.message[:500]
            job.save(update_fields=("error_message", "updated_at"))
    except AIEngineError as exc:
        message = _localized_error(exc)
        _mark_job_failed(job, error_code=exc.code, error_message=message)
        return _studio_context(
            request,
            form,
            error_message=message,
            status_code=_http_status_for_error(exc),
        )

    return redirect("studio")


@login_required
@require_GET
def generated_image(request, image_id):
    output = get_object_or_404(
        GeneratedImage.objects.select_related("job"),
        pk=image_id,
        job__owner=request.user,
    )
    response = FileResponse(
        output.image.open("rb"),
        content_type=output.mime_type,
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
