from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.utils import timezone
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import io
from .models import *

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Профиль'
    raw_id_fields = ['home_park']

class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'get_skill_level', 'is_staff']
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'userprofile__skill_level']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    
    @admin.display(description='Уровень навыка')
    def get_skill_level(self, obj):
        return obj.userprofile.skill_level if hasattr(obj, 'userprofile') else None

class EventParticipationInline(admin.TabularInline):
    model = EventParticipation
    extra = 1
    raw_id_fields = ['user']

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'event_type', 'skatepark', 'organizer', 'start_date', 'participant_count', 'is_upcoming']
    list_filter = ['event_type', 'start_date', 'skatepark', 'is_featured']
    search_fields = ['title', 'description', 'skatepark__name', 'organizer__username']
    raw_id_fields = ['organizer', 'skatepark']
    date_hierarchy = 'start_date'
    inlines = [EventParticipationInline]
    actions = ['generate_pdf_report', 'mark_as_completed']
    
    @admin.display(description='Участников', boolean=True)
    def participant_count(self, obj):
        return obj.participants.count()
    
    @admin.display(description='Предстоящее', boolean=True)
    def is_upcoming(self, obj):
        return obj.start_date > timezone.now()
    
    def generate_pdf_report(self, request, queryset):
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="events_report.pdf"'
        
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        
        p.setFont("Helvetica-Bold", 16)
        p.drawString(100, 800, "Отчет по событиям скейт-парков")
        p.setFont("Helvetica", 12)
        p.drawString(100, 780, f"Всего событий: {queryset.count()}")
        
        y_position = 750
        for event in queryset:
            if y_position < 100:
                p.showPage()
                y_position = 750
            
            p.drawString(100, y_position, f"• {event.title}")
            p.drawString(120, y_position - 15, f"Тип: {event.get_event_type_display()}")
            p.drawString(120, y_position - 30, f"Парк: {event.skatepark.name}")
            p.drawString(120, y_position - 45, f"Дата: {event.start_date.strftime('%d.%m.%Y %H:%M')}")
            p.drawString(120, y_position - 60, f"Участников: {event.participants.count()}")
            y_position -= 80
        
        p.save()
        pdf = buffer.getvalue()
        buffer.close()
        response.write(pdf)
        self.message_user(request, f"PDF отчет сгенерирован для {queryset.count()} событий")
        return response
    
    generate_pdf_report.short_description = "Сгенерировать PDF отчет"
    
    def mark_as_completed(self, request, queryset):
        updated = queryset.update(end_date=timezone.now())
        self.message_user(request, f"{updated} событий отмечены как завершенные")
    
    mark_as_completed.short_description = "Отметить как завершенные"

@admin.register(Skatepark)
class SkateparkAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'rating', 'review_count', 'is_active', 'is_featured']
    list_filter = ['city', 'is_active', 'is_featured', 'created_at']
    search_fields = ['name', 'city', 'address']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    actions = ['generate_park_pdf']
    
    @admin.display(description='Отзывов')
    def review_count(self, obj):
        return obj.reviews.count()
    
    def generate_park_pdf(self, request, queryset):
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'inline; filename="skateparks_info.pdf"'
        
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        
        p.setFont("Helvetica-Bold", 18)
        p.drawString(100, 800, "Информация о скейт-парках")
        
        y = 750
        for park in queryset:
            if y < 150:
                p.showPage()
                y = 750
            
            p.setFont("Helvetica-Bold", 12)
            p.drawString(100, y, park.name)
            p.setFont("Helvetica", 10)
            p.drawString(100, y - 20, f"Город: {park.city}")
            p.drawString(100, y - 35, f"Адрес: {park.address}")
            p.drawString(100, y - 50, f"Отзывов: {park.reviews.count()}")
            p.drawString(100, y - 65, f"Рейтинг: {park.rating}")
            y -= 90
        
        p.save()
        pdf = buffer.getvalue()
        buffer.close()
        response.write(pdf)
        return response
    
    generate_park_pdf.short_description = "Создать PDF с информацией о парках"

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['title', 'post_type', 'author', 'skatepark', 'created_at_short', 'is_new']
    list_filter = ['post_type', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    raw_id_fields = ['author', 'skatepark']
    date_hierarchy = 'created_at'
    
    @admin.display(description='Дата создания')
    def created_at_short(self, obj):
        return obj.created_at.strftime("%d.%m.%Y")
    
    @admin.display(description='Новый', boolean=True)
    def is_new(self, obj):
        return obj.is_new()

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['skatepark', 'author', 'rating', 'created_at_short']
    list_filter = ['rating', 'created_at', 'skatepark']
    search_fields = ['text', 'author__username', 'skatepark__name']
    raw_id_fields = ['author', 'skatepark']
    readonly_fields = ['created_at']
    
    @admin.display(description='Дата')
    def created_at_short(self, obj):
        return obj.created_at.strftime("%d.%m.%Y")

@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ['from_user', 'to_user', 'is_accepted', 'created_at_short']
    list_filter = ['is_accepted', 'created_at']
    raw_id_fields = ['from_user', 'to_user']
    
    @admin.display(description='Дата запроса')
    def created_at_short(self, obj):
        return obj.created_at.strftime("%d.%m.%Y")

@admin.register(FavoritePark)
class FavoriteParkAdmin(admin.ModelAdmin):
    list_display = ['user', 'skatepark', 'added_at']
    list_filter = ['added_at']
    raw_id_fields = ['user', 'skatepark']
    date_hierarchy = 'added_at'

@admin.register(SkillLevel)
class SkillLevelAdmin(admin.ModelAdmin):
    list_display = ['name', 'order', 'description_short']
    list_editable = ['order']
    
    @admin.display(description='Описание')
    def description_short(self, obj):
        return obj.description[:50] + "..." if len(obj.description) > 50 else obj.description

@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['user', 'role_type', 'permissions_granted']
    list_filter = ['role_type', 'permissions_granted']
    list_editable = ['role_type']
    search_fields = ['user__username', 'user__email']
    raw_id_fields = ['user']
    actions = ['make_moderator', 'make_user', 'make_admin']
    
    @admin.action(description="Назначить модераторами")
    def make_moderator(self, request, queryset):
        updated = queryset.update(role_type='moderator', permissions_granted=timezone.now())
        self.message_user(request, f"{updated} пользователей назначены модераторами")
    
    @admin.action(description="Назначить обычными пользователями")
    def make_user(self, request, queryset):
        updated = queryset.update(role_type='user', permissions_granted=None)
        self.message_user(request, f"{updated} пользователей назначены обычными пользователями")
    
    @admin.action(description="Назначить администраторами")
    def make_admin(self, request, queryset):
        updated = queryset.update(role_type='admin', permissions_granted=timezone.now())
        self.message_user(request, f"{updated} пользователей назначены администраторами")

admin.site.unregister(User)
admin.site.register(User, UserAdmin)