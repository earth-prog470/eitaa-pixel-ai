from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "eitaa_user_id", "created_at")
    search_fields = ("user__username", "display_name", "eitaa_user_id")
    list_select_related = ("user",)