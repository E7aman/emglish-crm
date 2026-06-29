from django.contrib import admin
from django.core.exceptions import ValidationError
from .models import Group, Student, MonthlyRecord, ActionLog
from django.apps import AppConfig
from django.contrib import admin
from django.contrib import admin
from django.db import models
from django import forms
from .models import Group, Student, MonthlyRecord, ActionLog, ReportDeadline

@admin.register(ReportDeadline)
class ReportDeadlineAdmin(admin.ModelAdmin):
    list_display = ('title', 'deadline_date', 'is_sent')
    
    # Подменяем стандартное текстовое поле даты на встроенный календарь Django
    formfield_overrides = {
        models.DateField: {'widget': forms.DateInput(attrs={'type': 'date'})},
    }

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('title', 'teacher')
    search_fields = ('title',)

    # Учитель должен видеть только свои группы
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(teacher=request.user)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'group')
    list_filter = ('group',)
    search_fields = ('full_name',)

    # Учитель видит только студентов своих групп
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(group__teacher=request.user)


@admin.register(MonthlyRecord)
class MonthlyRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'period', 'lessons_count', 'lesson_price', 'total_cost', 'status')
    list_editable = ('status', 'lessons_count', 'lesson_price')
    list_filter = ('status', 'period', 'student__group')
    
    # 1. Защита на уровне списка записей
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:  # Лучше проверять на superuser, т.к. учителя тоже is_staff
            return qs
        return qs.filter(student__group__teacher=request.user)

    # 2. Защита на уровне выпадающих списков (чтобы не выбрать чужого студента)
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "student" and not request.user.is_superuser:
            kwargs["queryset"] = Student.objects.filter(group__teacher=request.user)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    # 3. Реальный запрет на создание дублей (валидация при сохранении)
    def save_model(self, request, obj, form, change):
        if not change: # Только при создании новой записи
            exists = MonthlyRecord.objects.filter(
                student=obj.student, 
                period=obj.period
            ).exists()
            if exists:
                raise ValidationError(f"Запись для этого студента за период {obj.period} уже существует!")
        super().save_model(request, obj, form, change)


@admin.register(ActionLog)
class ActionLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action_text')
    list_filter = ('user', 'timestamp')
    readonly_fields = ('user', 'action_text', 'timestamp')

    # Логи вообще нельзя добавлять вручную или удалять через админку
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
    
from django.contrib import admin

# Переопределяем метод формирования списка приложений для главной страницы админки
def custom_get_app_list(request, app_label=None):
    app_list = admin.AdminSite.get_app_list(admin.site, request, app_label)
    
    # Фильтруем список: убираем модель Group из приложения auth
    for app in app_list:
        if app['app_label'] == 'auth':
            app['models'] = [m for m in app['models'] if m['object_name'].lower() != 'group']
            
    return app_list

# Намертво связываем наш фильтр со стандартной админкой
admin.site.get_app_list = custom_get_app_list