from django import forms
from django.conf import settings

from apps.ai_engine.catalog import DEFAULT_MODEL_ID, get_enabled_models, get_model
from apps.ai_engine.exceptions import InvalidGenerationInput
from apps.ai_engine.validation import (
    validate_image_to_image_request,
    validate_text_to_image_request,
)


class ImageGenerationForm(forms.Form):
    OPERATION_CHOICES = (
        ("text-to-image", "تولید تصویر از متن"),
        ("image-to-image", "ویرایش تصویر"),
    )

    operation = forms.ChoiceField(
        choices=OPERATION_CHOICES,
        label="نوع درخواست",
    )
    model_id = forms.ChoiceField(label="مدل تصویر")
    prompt = forms.CharField(
        max_length=2_000,
        label="توضیحات تصویر",
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    source_image = forms.FileField(
        required=False,
        label="تصویر ورودی",
    )
    size = forms.ChoiceField(required=False, label="اندازه")
    quality = forms.ChoiceField(required=False, label="کیفیت")
    output_count = forms.ChoiceField(label="تعداد خروجی")
    confirm_cost = forms.BooleanField(
        required=True,
        label="هزینهٔ احتمالی تولید تصویر را می‌پذیرم.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        models = get_enabled_models()
        if not self.is_bound:
            default_model_id = (
                DEFAULT_MODEL_ID
                if any(model.model_id == DEFAULT_MODEL_ID for model in models)
                else (models[0].model_id if models else "")
            )
            self.initial.setdefault("model_id", default_model_id)
            self.initial.setdefault("output_count", "1")
        self.fields["model_id"].choices = [
            (model.model_id, model.display_name) for model in models
        ]
        self.fields["output_count"].choices = [
            (str(count), str(count))
            for count in range(1, settings.AI_ENGINE_MAX_IMAGES + 1)
        ]
        model_id = self.data.get("model_id") if self.is_bound else DEFAULT_MODEL_ID
        try:
            model = get_model(model_id)
        except InvalidGenerationInput:
            model = next(
                (model for model in models if model.model_id == DEFAULT_MODEL_ID),
                models[0] if models else None,
            )
        self.fields["size"].choices = [("", "پیش‌فرض مدل")] + [
            (size, size) for size in model.sizes
        ] if model else [("", "پیش‌فرض مدل")]
        self.fields["quality"].choices = [("", "پیش‌فرض مدل")] + [
            (quality, quality) for quality in model.qualities
        ] if model else [("", "پیش‌فرض مدل")]

    def clean(self):
        cleaned_data = super().clean()
        operation = cleaned_data.get("operation")
        model_id = cleaned_data.get("model_id")
        prompt = cleaned_data.get("prompt")
        output_count = cleaned_data.get("output_count")
        if not all((operation, model_id, prompt, output_count)):
            return cleaned_data

        image = cleaned_data.get("source_image")
        try:
            if operation == "image-to-image":
                if image is None:
                    raise InvalidGenerationInput("تصویر ورودی را انتخاب کنید.")
                validate_image_to_image_request(
                    prompt,
                    image,
                    model_id=model_id,
                    size=cleaned_data.get("size", ""),
                    quality=cleaned_data.get("quality", ""),
                    output_count=int(output_count),
                )
            else:
                validate_text_to_image_request(
                    prompt,
                    model_id=model_id,
                    size=cleaned_data.get("size", ""),
                    quality=cleaned_data.get("quality", ""),
                    output_count=int(output_count),
                )
        except (InvalidGenerationInput, ValueError):
            message = (
                "تصویر ورودی معتبر نیست؛ تصویر JPEG، PNG یا WebP با اندازهٔ مجاز انتخاب کنید."
                if operation == "image-to-image" and image is not None
                else "مدل، متن، اندازه، کیفیت یا تعداد خروجی با گزینه‌های مجاز سازگار نیست."
            )
            self.add_error(None, message)
        return cleaned_data
