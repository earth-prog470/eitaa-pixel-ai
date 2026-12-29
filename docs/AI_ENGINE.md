# هستهٔ موتور هوش مصنوعی

## محدودهٔ فعلی

`apps.ai_engine` یک لایهٔ سرویس مستقل از Django view و یک مرز Provider برای تبدیل متن به تصویر و تصویر به تصویر دارد. Provider پیش‌فرض با `AI_ENGINE_PROVIDER=mock` انتخاب می‌شود. این `DemoProvider` فقط وضعیت `DEMO` و پیام فارسیِ صریح برمی‌گرداند؛ هیچ تصویر تولید نمی‌کند، هیچ فایل تصویری ذخیره یا ارسال نمی‌کند و هیچ سرویس واقعی را فراخوانی نمی‌کند.

در این مرحله Provider تجاری یا شبکه‌ای، SDK ارائه‌دهنده و مدل پایگاه‌دادهٔ job وجود ندارد. انتخاب/فعال‌سازی چنین سرویسی به تصمیم دربارهٔ Provider و تأیید صریح مالک محصول نیاز دارد.

## اجزای معماری

- `domain.py`: درخواست‌های معتبر، نتیجهٔ استاندارد و وضعیت‌های `PENDING`، `PROCESSING`، `SUCCEEDED`، `DEMO` و `FAILED`.
- `providers/base.py`: قراردادهای مستقل `TextToImageProvider` و `ImageToImageProvider`؛ یک Provider می‌تواند یک یا هر دو قابلیت را پیاده کند.
- `providers/registry.py`: ثبت factory با شناسهٔ کوچک و انتخاب Provider از `AI_ENGINE_PROVIDER`. ثبت Provider تکراری یا انتخاب ثبت‌نشده خطای آشکار ایجاد می‌کند.
- `providers/demo.py`: اجرای محلی بی‌هزینه و غیرمولد که با `demo=True` و وضعیت `DEMO` قابل تشخیص است.
- `validation.py`: اعتبارسنجی متن، ابعاد، strength و محتوای تصویر پیش از واگذاری به Provider.
- `services.py`: هماهنگ‌کنندهٔ synchronous برای اعتبارسنجی، بررسی capability، اجرا و اعلان تغییر وضعیت؛ به UI یا ذخیره‌سازی وابسته نیست.
- `credentials.py`: خواندن اعتبارنامه از محیط فرایند، بدون مقدار پیش‌فرض، ثبت در log یا قرار دادن آن در نتیجهٔ کاربر.

اعلان اختیاری `on_status_change` وضعیت `PROCESSING` و سپس وضعیت نهایی را برای مصرف‌کنندهٔ سرویس گزارش می‌کند. خطاهای مدیریت‌شده وضعیت `FAILED` را پیش از انتشار exception اعلام می‌کنند. این وضعیت‌ها در فاز فعلی در پایگاه‌داده ذخیره نمی‌شوند و به‌معنای صف یا اجرای ناهمگام نیستند.

## ورودی و خروجی

- prompt و negative prompt حداکثر ۲٬۰۰۰ نویسه‌اند؛ prompt اصلی خالی پذیرفته نمی‌شود.
- ابعاد text-to-image باید مضربی از ۸ و بین ۶۴ تا ۲٬۰۴۸ پیکسل باشند.
- تصویر ورودی حداکثر ۱۰ مگابایت است و محتوا، نه پسوند یا MIME ارسالی مرورگر، باید واقعاً JPEG، PNG یا WebP باشد.
- هر ضلع تصویر باید حداکثر ۲٬۰۴۸ پیکسل و تعداد کل پیکسل‌ها حداکثر ۲۰ میلیون باشد؛ فایل نامعتبر یا مشکوک به decompression bomb رد می‌شود.
- strength باید عدد متناهی بین صفر و یک باشد.
- Provider واقعی باید `GenerationResult` با بایت‌های تصویر و MIME معتبر بازگرداند. Provider دمو مجاز به ادعای موفقیت واقعی یا بازگرداندن تصویر تولیدشده نیست.

## استفاده از Service Layer

```python
from apps.ai_engine.services import GenerationService

result = GenerationService().text_to_image(
    "یک منظرهٔ کوهستانی",
    on_status_change=lambda status: print(status.value),
)
if result.demo:
    # خروجی نمایشی است و تصویر واقعی ندارد.
    ...
```

برای تصویر به تصویر، `GenerationService.image_to_image(prompt, uploaded_file, strength=0.75)` را با فایل آپلودشده فراخوانی کنید. قبل از اجرای Provider، فایل به بایت‌های محدود و اعتبارسنجی‌شده تبدیل می‌شود.

## انتخاب و اتصال Provider واقعی

۱. پیش از انتخاب سرویس، تأیید محصول و امنیت را برای هزینه، دادهٔ ارسالی، نگهداری، منطقهٔ پردازش و شرایط Provider دریافت کنید. این مخزن فعلاً Provider مشخصی را انتخاب نکرده است.
۲. یک adapter در `apps.ai_engine.providers/` بسازید که `TextToImageProvider` و/یا `ImageToImageProvider` را پیاده کند. ورودی آن فقط request معتبر سرویس باشد و خروجی آن `GenerationResult`.
۳. Provider را با `register_provider("provider-id", ProviderClass)` در مرحلهٔ راه‌اندازی Django ثبت کنید؛ به‌طور پیش‌فرض آن را انتخاب نکنید.
۴. فقط پس از تأیید، `AI_ENGINE_PROVIDER` را در `.env` محلی یا تنظیمات محرمانهٔ محیط استقرار به شناسهٔ همان Provider تغییر دهید.
۵. adapter باید `self.timeout_seconds` را به timeout صریح client شبکه بدهد؛ timeout را به `TimeoutError` و خطاهای شناخته‌شدهٔ شبکه/Provider را به `ProviderRequestError` نگاشت کند. Service خطای timeout را به `ProviderTimeoutError` تبدیل می‌کند و آن را نمی‌بلعد.
۶. کلید را فقط از محیط با `get_required_api_key("AI_ENGINE_API_KEY")` بخوانید. مقدار کلید نباید در کد، پاسخ HTTP، پیام exception، log، تست ثبت‌شده یا Git ظاهر شود. `.env` محلی در Git نادیده گرفته شده؛ فایل نمونه تنها placeholder دارد.
۷. قبل از انتخاب Provider واقعی، تست contract برای هر capability، timeout، پاسخ ناقص، MIME پاسخ، شکست شبکه و رفتار کلید مفقود بنویسید؛ محدودیت اندازه و اعتبارسنجی پاسخ دریافتی را نیز در adapter اعمال کنید.

هیچ endpoint یا UI برای اجرای تولید تصویر در این فاز افزوده نشده است.
