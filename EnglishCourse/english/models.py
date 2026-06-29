from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

# ==========================================
# 1. СТРУКТУРНЫЕ МОДЕЛИ (Группы и Студенты)
# ==========================================

class Group(models.Model):
    title = models.CharField(max_length=100)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teaching_groups') 

    def __str__(self):
        return self.title


class Student(models.Model):
    group = models.ForeignKey(
        Group, 
        on_delete=models.CASCADE, 
        related_name='students', 
        verbose_name="Группа"
    )
    full_name = models.CharField("ФИО Студента", max_length=100)
    
    # --- НОВЫЕ ПОЛЯ ---
    phone_number = models.CharField("Контактный номер", max_length=20, blank=True, null=True)
    deadline = models.DateField("Дедлайн", blank=True, null=True)

    def __str__(self):
        return self.full_name


# ==========================================
# 2. ФИНАНСОВЫЕ МОДЕЛИ (Записи об оплате)
# ==========================================

class MonthlyRecord(models.Model):
    STATUS_CHOICES = [
        ('NOT_PAID', 'Не оплачено'),
        ('PAID', 'Оплачено'),
        ('DEBT', 'Долг / Постоплата'),
    ]

    student = models.ForeignKey(
        Student, 
        on_delete=models.CASCADE, 
        related_name='monthly_records',
        verbose_name="Студент"
    )
    period = models.DateField("Месяц отчета", default=timezone.now)
    lessons_count = models.PositiveIntegerField("Кол-во уроков", default=0)
    lesson_price = models.DecimalField("Стоимость урока", max_digits=8, decimal_places=2, default=0)
    status = models.CharField(
        "Статус оплаты", 
        max_length=10, 
        choices=STATUS_CHOICES, 
        default='NOT_PAID'
    )

    class Meta:
        verbose_name = "Запись за месяц"
        verbose_name_plural = "Записи за месяц"
        unique_together = ('student', 'period')

    @property
    def total_cost(self):
        return self.lessons_count * self.lesson_price

    def __str__(self):
        return f"{self.student.full_name} — {self.period.strftime('%B %Y')}"


# ==========================================
# 3. СИСТЕМА ЛОГИРОВАНИЯ (История действий)
# ==========================================

class ReportDeadline(models.Model):
    """Глобальные дедлайны для сдачи отчетов, которые выставляет админ"""
    title = models.CharField("Название отчета / Период", max_length=100)
    deadline_date = models.DateField("Дата дедлайна")
    is_sent = models.BooleanField("Уведомление отправлено", default=False)

    class Meta:
        verbose_name = "Дедлайн отчетов"
        verbose_name_plural = "Дедлайны отчетов"

    def __str__(self):
        return f"{self.title} — {self.deadline_date.strftime('%d.%m.%Y')}"

class ActionLog(models.Model):
    """Модель для хранения истории действий пользователей в системе"""
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='action_logs',
        verbose_name="Кто совершил действие"
    )
    action_text = models.CharField("Что сделано", max_length=255)
    timestamp = models.DateTimeField("Дата и время", auto_now_add=True)

    class Meta:
        ordering = ['-timestamp'] # Свежие действия всегда вверху
        verbose_name = "Лог действия"
        verbose_name_plural = "Логи действий"

    def __str__(self):
        return f"[{self.timestamp.strftime('%d.%m.%Y %H:%M')}] {self.user.username}: {self.action_text}"
    
class Message(models.Model):
    sender = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='sent_messages', 
        verbose_name="Отправитель"
    )
    recipient = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='received_messages', 
        verbose_name="Получатель"
    )
    text = models.TextField("Текст сообщения")
    timestamp = models.DateTimeField("Время отправки", auto_now_add=True)
    is_read = models.BooleanField("Прочитано", default=False)

    class Meta:
        ordering = ['timestamp']
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"

    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username}: {self.text[:20]}"