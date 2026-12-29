# PixelAI Studio

پیکسل‌ای‌آی استودیو یک پایهٔ فارسی و موبایل‌محور برای مینی‌اپ ویرایش تصویر در وب‌ویوی ایتا است. هستهٔ AI Engine دارای قراردادهای Provider و یک Demo غیرمولد است؛ تولید واقعی تصویر و اتصال به سرویس خارجی هنوز فعال نیست.

## راه‌اندازی محلی در ویندوز

Python 3.10 یا جدیدتر را نصب کنید، سپس در PowerShell از ریشهٔ پروژه اجرا کنید:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

در فایل محلی `.env` یک `DJANGO_SECRET_KEY` قوی و تصادفی قرار دهید و میزبان‌های مجاز را متناسب با محیط خود تنظیم کنید. `.env` محرمانه است و نباید commit شود. سپس:

```powershell
python manage.py migrate
python manage.py check
python manage.py test apps.studio
python manage.py runserver
```

صفحهٔ اصلی در `http://127.0.0.1:8000/` و بررسی سلامت در `http://127.0.0.1:8000/health/` در دسترس هستند. جزئیات متغیرها و اجرای امن‌تر در [راهنمای استقرار](docs/DEPLOYMENT.md) آمده است.

## ساختار

- `config/`: تنظیمات و مسیرهای اصلی Django
- `apps/`: برنامه‌های `accounts`، `eitaa`، `studio`، `ai_engine`، `projects` و `credits`
- `templates/` و `static/`: قالب‌ها و منابع رابط فارسی
- `docs/`: تصمیم‌های طراحی و راهنماهای پروژه

برای جزئیات معماری به [ARCHITECTURE](docs/ARCHITECTURE.md) و برای محدودهٔ این مرحله به [CHANGELOG](docs/CHANGELOG.md) مراجعه کنید.

مستندات معماری و اتصال آیندهٔ سرویس در [AI_ENGINE](docs/AI_ENGINE.md) است. به‌صورت پیش‌فرض `AI_ENGINE_PROVIDER=mock` خروجی را فقط با برچسب دمو گزارش می‌کند. هیچ API Key یا سرویس واقعی فعال نشده است.
