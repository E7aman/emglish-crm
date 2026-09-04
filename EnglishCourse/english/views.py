from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from datetime import datetime

from .models import Group, Student, MonthlyRecord, ActionLog

from django.contrib.auth.decorators import login_required

from django.core.mail import send_mail
from django.conf import settings

@login_required
def root_redirect_view(request):
    return redirect('group_list')

# ==========================================
# 1. ДАШБОРД: СПИСОК ГРУПП
# ==========================================
class GroupListView(LoginRequiredMixin, ListView):
    model = Group
    template_name = 'english/group_list.html'
    context_object_name = 'groups'

    def get_queryset(self):
        # Админ видит все группы, препод — только свои
        if self.request.user.is_staff:
            qs = Group.objects.all().select_related('teacher')
            teacher_id = self.request.GET.get('teacher')
            if teacher_id:
                qs = qs.filter(teacher_id=teacher_id)
            return qs
        return Group.objects.filter(teacher=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Список преподов для фильтра доступен только админу
        if self.request.user.is_staff:
            context['teachers'] = User.objects.filter(
                teaching_groups__isnull=False
            ).distinct().order_by('username')
            selected_teacher = self.request.GET.get('teacher')
            context['selected_teacher'] = int(selected_teacher) if selected_teacher else None
        return context


# ==========================================
# 2. ЖУРНАЛ ОПЛАТ ГРУППЫ ЗА МЕСЯЦ
# ==========================================
class GroupPaymentJournalView(LoginRequiredMixin, View):
    
    def get(self, request, group_id):
        # Получаем группу, проверяя права (если не админ и группа не его — 404)
        if request.user.is_staff:
            group = get_object_or_404(Group, id=group_id)
        else:
            group = get_object_or_404(Group, id=group_id, teacher=request.user)

        # Определяем период (месяц). Если не передан в URL, берем текущий
        period_str = request.GET.get('period', timezone.now().strftime('%Y-%m'))
        try:
            # Превращаем '2026-06' в полноценную дату '2026-06-01'
            period_date = datetime.strptime(period_str, '%Y-%m').date()
        except ValueError:
            period_date = timezone.now().date().replace(day=1)

        # Вытаскиваем всех студентов группы
        students = group.students.all()

        # Для каждого студента ищем или создаем запись за этот месяц
        journal_data = []
        for student in students:
            # get_or_create автоматически создаст пустую запись, если её еще нет
            record, created = MonthlyRecord.objects.get_or_create(
                student=student,
                period=period_date,
                defaults={'lessons_count': 0, 'lesson_price': 0, 'status': 'NOT_PAID'}
            )
            journal_data.append({
                'student': student,
                'record': record,
                'total_cost': record.total_cost  # Считается через @property модели
            })

        context = {
            'group': group,
            'journal_data': journal_data,
            'current_period': period_str,
            'status_choices': MonthlyRecord.STATUS_CHOICES
        }
        return render(request, 'english/journal.html', context)

    def post(self, request, group_id):
        # Сохранение изменений, присланных преподом/админом
        if request.user.is_staff:
            group = get_object_or_404(Group, id=group_id)
        else:
            group = get_object_or_404(Group, id=group_id, teacher=request.user)

        period_str = request.POST.get('period')
        period_date = datetime.strptime(period_str, '%Y-%m').date()

        # Проходимся по всем студентам группы и собираем данные из формы
        for student in group.students.all():
            record = get_object_or_404(MonthlyRecord, student=student, period=period_date)
            
            # Получаем данные из POST-запроса по ID студента
            lessons_count = request.POST.get(f'lessons_{student.id}', 0)
            lesson_price = request.POST.get(f'price_{student.id}', 0)
            status = request.POST.get(f'status_{student.id}', 'NOT_PAID')

            # Проверяем, изменилось ли что-то, чтобы не спамить в логи зря
            if (record.lessons_count != int(lessons_count) or 
                float(record.lesson_price) != float(lesson_price) or 
                record.status != status):
                
                # Обновляем запись
                record.lessons_count = int(lessons_count)
                record.lesson_price = float(lesson_price)
                record.status = status
                record.save()

                # СРАЗУ ПИШЕМ В ИСТОРИЮ (ActionLog)
                ActionLog.objects.create(
                    user=request.user,
                    action_text=f"Группа '{group.title}': обновил ведомость студента {student.full_name} за {period_date.strftime('%m.%Y')}. Статус: {record.get_status_display()}, Уроков: {lessons_count}, Итого: {record.total_cost}."
                )

        return redirect(f"{request.path}?period={period_str}")


# ==========================================
# 3. ПРОСМОТР ИСТОРИИ ДЕЙСТВИЙ
# ==========================================
class AuditLogListView(LoginRequiredMixin, ListView):
    model = ActionLog
    template_name = 'english/audit_log.html'
    context_object_name = 'logs'
    paginate_by = 50  # Пагинация, чтобы страница не висла от тысяч логов

    def get_queryset(self):
        # Админ видит логи всех пользователей системы
        if self.request.user.is_staff:
            # Если в GET передан id конкретного препода, фильтруем по нему
            user_id = self.request.GET.get('user_id')
            if user_id:
                return ActionLog.objects.filter(user_id=user_id).select_related('user')
            return ActionLog.objects.all().select_related('user')
            
        # Препод видит строго только свою историю действий
        return ActionLog.objects.filter(user=self.request.user)
    
from django.views.generic import CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

# ==========================================
# CRUD ДЛЯ ГРУПП
# ==========================================

class GroupCreateView(LoginRequiredMixin, CreateView):
    model = Group
    fields = ['title']
    template_name = 'english/group_form.html'
    success_url = reverse_lazy('group_list')

    def form_valid(self, form):
        # Автоматически назначаем текущего препода автором группы
        form.instance.teacher = self.request.user
        response = super().form_valid(form)
        # Логируем действие
        ActionLog.objects.create(
            user=self.request.user,
            action_text=f"Создал новую группу: '{form.instance.title}'"
        )
        return response


class GroupUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Group
    fields = ['title']
    template_name = 'english/group_form.html'
    success_url = reverse_lazy('group_list')
    pk_url_kwarg = 'group_id'

    def test_func(self):
        # Изменять группу может только её препод или админ
        group = self.get_object()
        return self.request.user.is_staff or group.teacher == self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        ActionLog.objects.create(
            user=self.request.user,
            action_text=f"Изменил название группы на: '{form.instance.title}'"
        )
        return response


class GroupDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Group
    template_name = 'english/group_confirm_delete.html'
    success_url = reverse_lazy('group_list')
    pk_url_kwarg = 'group_id'

    def test_func(self):
        group = self.get_object()
        return self.request.user.is_staff or group.teacher == self.request.user

    # ДОБАВИТЬ ЭТОТ МЕТОД:
    def get(self, request, *args, **kwargs):
        return redirect('group_list')

    def post(self, request, *args, **kwargs):
        group = self.get_object()
        ActionLog.objects.create(
            user=request.user,
            action_text=f"Удалил группу '{group.title}' и всех её студентов."
        )
        return super().post(request, *args, **kwargs)


class StudentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Student
    template_name = 'english/student_confirm_delete.html'
    pk_url_kwarg = 'student_id'

    def get_success_url(self):
        return reverse_lazy('group_journal', kwargs={'group_id': self.object.group.id})

    def test_func(self):
        student = self.get_object()
        return self.request.user.is_staff or student.group.teacher == self.request.user

    # ДОБАВИТЬ ЭТОТ МЕТОД:
    def get(self, request, *args, **kwargs):
        student = self.get_object()
        return redirect('group_journal', group_id=student.group.id)

    def post(self, request, *args, **kwargs):
        student = self.get_object()
        ActionLog.objects.create(
            user=request.user,
            action_text=f"Удалил студента {student.full_name} из группы '{student.group.title}'"
        )
        return super().post(request, *args, **kwargs)

# ==========================================
# CRUD ДЛЯ СТУДЕНТОВ
# ==========================================

class StudentCreateView(LoginRequiredMixin, CreateView):
    model = Student
    fields = ['full_name', 'group', 'phone_number', 'deadline'] # Добавили поля
    template_name = 'english/student_form.html'

    def get_success_url(self):
        # После создания возвращаем препода в журнал этой группы
        return reverse_lazy('group_journal', kwargs={'group_id': self.object.group.id})

    def form_valid(self, form):
        response = super().form_valid(form)
        ActionLog.objects.create(
            user=self.request.user,
            action_text=f"Добавил студента {form.instance.full_name} в группу '{form.instance.group.title}'"
        )
        return response


class StudentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Student
    fields = ['full_name', 'group', 'phone_number', 'deadline'] # Добавили поля
    template_name = 'english/student_form.html'
    pk_url_kwarg = 'student_id'

    def get_success_url(self):
        return reverse_lazy('group_journal', kwargs={'group_id': self.object.group.id})

    def test_func(self):
        # Редактировать студента может только препод его группы или админ
        student = self.get_object()
        return self.request.user.is_staff or student.group.teacher == self.request.user

from django.contrib.auth.models import User
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy

class TeacherSettingsView(LoginRequiredMixin, UpdateView):
    model = User
    fields = ['email']  # Показываем только поле email, чтобы препод не изменил чужие данные или свой логин
    template_name = 'english/profile_form.html'
    success_url = reverse_lazy('group_list')  # После успешного сохранения возвращаем на список групп[cite: 6, 7]

    def get_object(self, queryset=None):
        # Метод гарантирует, что Django подставит для редактирования ТОЛЬКО текущего залогиненного препода
        return self.request.user
    
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.db.models import Q
from .models import Message

class ChatView(LoginRequiredMixin, ListView):
    template_name = 'english/chat.html'
    context_object_name = 'users'
    model = User

    def get_queryset(self):
        # Показываем всех активных пользователей системы, кроме себя самого
        return User.objects.exclude(id=self.request.user.id).filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Смотрим, выбран ли конкретный чат в параметре URL (?with_user=ID)
        active_user_id = self.request.GET.get('with_user')
        if active_user_id:
            recipient = get_object_or_404(User, id=active_user_id)
            context['active_recipient'] = recipient
            
            # Вытягиваем переписку текущего юзера с выбранным собеседником (в обе стороны)
            context['messages_history'] = Message.objects.filter(
                (Q(sender=self.request.user) & Q(recipient=recipient)) |
                (Q(sender=recipient) & Q(recipient=self.request.user))
            ).select_related('sender', 'recipient')
            
            # Автоматически помечаем новые сообщения от этого человека как прочитанные
            Message.objects.filter(sender=recipient, recipient=self.request.user, is_read=False).update(is_read=True)
            
        return context

    def post(self, request, *args, **kwargs):
        """Обработка отправки нового сообщения через форму"""
        recipient_id = request.GET.get('with_user')
        text = request.POST.get('text', '').strip()
        
        if recipient_id and text:
            recipient = get_object_or_404(User, id=recipient_id)
            # Записываем сообщение в базу
            Message.objects.create(
                sender=request.user,
                recipient=recipient,
                text=text
            )
            
        # Защита от дублирования сообщений при обновлении страницы (F5)
        return redirect(f"{request.path}?with_user={recipient_id}")