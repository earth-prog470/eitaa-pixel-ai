# PixelAI Studio

پیکسل‌ای‌آی استودیو یک مینی‌اپ فارسی و موبایل‌محور برای تولید و ویرایش تصویر است. هستهٔ تصویر از کاتالوگ مدل و معماری قابل‌تعویض Provider استفاده می‌کند؛ AvalAI تنها با تنظیم صریح اپراتور فعال می‌شود.

## راه‌اندازی محلی در ویندوز

Python 3.10 یا جدیدتر را نصب کنید، سپس در PowerShell از ریشهٔ پروژه اجرا کنید:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

در فایل محلی `.env` یک `DJANGO_SECRET_KEY` قوی و تصادفی قرار دهید و میزبان‌های مجاز را متناسب با محیط خود تنظیم کنید. `.env` محرمانه است و نباید commit شود. سپس:

```powershell
python manage.py migrate
python manage.py check
python manage.py test apps.studio
python manage.py runserver
```

صفحهٔ اصلی در `http://127.0.0.1:8000/` و بررسی سلامت در `http://127.0.0.1:8000/health/` در دسترس هستند. جزئیات متغیرها و اجرای امن‌تر در [راهنمای استقرار](docs/DEPLOYMENT.md) آمده است.

برای ورود به استودیو یک کاربر بسازید:

```powershell
python manage.py createsuperuser
```

سپس به `/accounts/login/` بروید. Provider پیش‌فرض `mock` است و فقط Demo غیرمولد نشان می‌دهد. برای فعال‌کردن AvalAI، در `.env` خصوصی `AI_ENGINE_PROVIDER=avalai` و `AVALAI_API_KEY` را تنظیم کنید. کلید را در کد یا مرورگر قرار ندهید. هر درخواست در رابط نیازمند تأیید مستقل کاربر است و ممکن است هزینه داشته باشد؛ دسترسی مدل‌ها به حساب AvalAI وابسته است. تست‌ها هیچ API واقعی یا هزینه‌داری اجرا نمی‌کنند. جزئیات مدل‌ها و محدودیت‌های دسترسی در [مستندات AI Engine](docs/AI_ENGINE.md) آمده است.

## ساختار

- `config/`: تنظیمات و مسیرهای اصلی Django
- `apps/`: برنامه‌های `accounts`، `eitaa`، `studio`، `ai_engine`، `projects` و `credits`
- `templates/` و `static/`: قالب‌ها و منابع رابط فارسی
- `docs/`: تصمیم‌های طراحی و راهنماهای پروژه

برای جزئیات معماری به [ARCHITECTURE](docs/ARCHITECTURE.md) و برای محدودهٔ این مرحله به [CHANGELOG](docs/CHANGELOG.md) مراجعه کنید.

مدل‌ها و گزینه‌های مجاز در کاتالوگ Backend تعریف شده‌اند. تصاویر خروجی خصوصی‌اند و فقط پس از احراز هویت و تطبیق مالکیت قابل دریافت هستند. تنظیم میزبان URL خروجی و cache توزیع‌شده برای production در [AI_ENGINE](docs/AI_ENGINE.md) و [SECURITY](docs/SECURITY.md) توضیح داده شده است.

ورود نام کاربری Django و مدیر حفظ شده‌اند. ورود یکپارچه ایتا فقط در صورت تنظیم توکن سمت سرور فعال می‌شود؛ نحوهٔ تنظیم SDK رسمی، اعتبارسنجی `initData` و cache اشتراکی در [راهنمای ورود ایتا](docs/EITAA_INTEGRATION.md) آمده است.
