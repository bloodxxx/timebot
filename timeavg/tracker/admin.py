# -*- coding: utf-8 -*-
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, SearchEntry, News, DirectMessage


def grant_premium(modeladmin, request, queryset):
    queryset.update(is_premium=True)
grant_premium.short_description = 'Выдать премиум'


def revoke_premium(modeladmin, request, queryset):
    queryset.update(is_premium=False)
revoke_premium.short_description = 'Забрать премиум'


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'is_premium', 'current_mmr', 'is_staff', 'date_joined')
    list_filter = ('is_premium', 'is_staff', 'is_superuser')
    actions = [grant_premium, revoke_premium]

    fieldsets = UserAdmin.fieldsets + (
        ('Игровые данные', {
            'fields': ('current_mmr', 'current_behavior', 'avatar'),
        }),
        ('Оформление профиля', {
            'fields': ('is_premium', 'profile_bg', 'nick_color'),
        }),
    )


@admin.register(SearchEntry)
class SearchEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'rounded_mmr', 'behavior_score', 'duration_formatted', 'is_party', 'created_at')
    list_filter = ('is_party',)
    search_fields = ('user__username',)
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'is_user_post', 'created_at')
    list_filter = ('is_user_post',)
    search_fields = ('title', 'text')
    readonly_fields = ('created_at',)


@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'read', 'created_at')
    list_filter = ('read',)
    search_fields = ('sender__username', 'recipient__username')
    readonly_fields = ('created_at',)
