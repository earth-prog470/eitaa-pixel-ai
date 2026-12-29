# PixelAI Studio

پیکسل‌ای‌آی استودیو یک پایهٔ فارسی و موبایل‌محور برای مینی‌اپ ویرایش تصویر در وب‌ویوی ایتا است. این مرحله فقط زیرساخت Django، داشبورد و مسیرهای پایه را فراهم می‌کند؛ تولید یا ویرایش تصویر هنوز پیاده‌سازی نشده است.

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
