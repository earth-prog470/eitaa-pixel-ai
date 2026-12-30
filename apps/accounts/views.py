from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.eitaa.authentication import (
    EitaaAuthenticationError,
    verify_init_data,
)

from .models import UserProfile
from .services import get_or_create_eitaa_user


@require_POST
@never_cache
def eitaa_login(request):
    bot_token = settings.EITAA_BOT_TOKEN
    if not bot_token:
        return HttpResponse(
            "ورود ایتا در این محیط پیکربندی نشده است.",
            status=503,
        )

    try:
        identity = verify_init_data(
            request.POST.get("init_data", ""),
            bot_token=bot_token,
            max_age_seconds=settings.EITAA_AUTH_MAX_AGE_SECONDS,
        )
    except EitaaAuthenticationError:
        return HttpResponse("دادهٔ احراز هویت ایتا معتبر نیست.", status=400)

    replay_key = f"eitaa-login:{identity.replay_key}"
    if not cache.add(
        replay_key,
        "1",
        timeout=settings.EITAA_AUTH_MAX_AGE_SECONDS,
    ):
        return HttpResponse(
            "این درخواست ورود قبلاً استفاده شده است.",
            status=409,
        )

    user, _ = get_or_create_eitaa_user(identity)
    login(
        request,
        user,
        backend="django.contrib.auth.backends.ModelBackend",
    )
    return redirect(settings.LOGIN_REDIRECT_URL)


@login_required
@require_GET
@never_cache
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return render(
        request,
        "accounts/profile.html",
        {"profile": user_profile},
    )