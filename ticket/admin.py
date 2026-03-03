from django.contrib import admin
from .models import Ticket, Comment, Attachment, ActivityLog


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


class ActivityLogInline(admin.TabularInline):
    model = ActivityLog
    extra = 0
    readonly_fields = ['action', 'description', 'created_at']
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'priority', 'created_at', 'updated_at']
    list_filter = ['status', 'priority', 'created_at']
    search_fields = ['title', 'description']
    inlines = [CommentInline, AttachmentInline, ActivityLogInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'author_name', 'created_at']
    list_filter = ['created_at']
    search_fields = ['content', 'author_name']


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'filename', 'uploaded_at']
    list_filter = ['uploaded_at']
    search_fields = ['filename']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'action', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['description']
    readonly_fields = ['ticket', 'action', 'description', 'created_at']
