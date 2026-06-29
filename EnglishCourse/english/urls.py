from django.urls import path
from .views import (
    GroupListView, GroupPaymentJournalView, AuditLogListView, root_redirect_view,
    GroupCreateView, GroupUpdateView, GroupDeleteView,
    StudentCreateView, StudentUpdateView, StudentDeleteView,
    TeacherSettingsView, 
    ChatView
)

urlpatterns = [
    path('', root_redirect_view, name='root_redirect'),
    path('groups/', GroupListView.as_view(), name='group_list'),
    path('groups/<int:group_id>/', GroupPaymentJournalView.as_view(), name='group_journal'),
    path('logs/', AuditLogListView.as_view(), name='audit_logs'),
    
    # URL-адреса для управления Группами (CRUD)
    path('groups/add/', GroupCreateView.as_view(), name='group_create'),
    path('groups/<int:group_id>/edit/', GroupUpdateView.as_view(), name='group_update'),
    path('groups/<int:group_id>/delete/', GroupDeleteView.as_view(), name='group_delete'),

    # URL-адреса для управления Студентами (CRUD)
    path('students/add/', StudentCreateView.as_view(), name='student_create'),
    path('students/<int:student_id>/edit/', StudentUpdateView.as_view(), name='student_update'),
    path('students/<int:student_id>/delete/', StudentDeleteView.as_view(), name='student_delete'),
    
    # 2. НОВЫЙ МАРШРУТ ДЛЯ НАСТРОЕК ПРОФИЛЯ ПРЕПОДАВАТЕЛЯ
    path('settings/', TeacherSettingsView.as_view(), name='teacher_settings'),

    path('chat/', ChatView.as_view(), name='chat'),
]