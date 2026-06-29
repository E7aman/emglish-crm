from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from ...models import ReportDeadline
from datetime import date, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Проверяет дедлайны отчетов и за 1 день до даты шлёт напоминание преподавателям'

    def handle(self, *args, **options):
        tomorrow = date.today() + timedelta(days=1)

        self.stdout.write(f"Ищем дедлайны на дату: {tomorrow.strftime('%d.%m.%Y')}")

        # deadline_date — это DateField, сравниваем напрямую
        active_deadlines = ReportDeadline.objects.filter(
            deadline_date=tomorrow,
            is_sent=False
        )

        if not active_deadlines.exists():
            self.stdout.write(self.style.WARNING('На завтра дедлайнов не найдено.'))
            return

        # Все активные преподаватели (не staff) с заполненным email
        teachers = User.objects.filter(is_staff=False, is_active=True).exclude(email='')

        if not teachers.exists():
            self.stdout.write(self.style.WARNING('Нет преподавателей с заполненным email.'))
            return

        recipient_list = [teacher.email for teacher in teachers]

        for deadline in active_deadlines:
            subject = f"⚠️ Завтра дедлайн сдачи отчетов: {deadline.title}"
            message = (
                f"Уважаемые преподаватели!\n\n"
                f"Напоминаем, что завтра ({tomorrow.strftime('%d.%m.%Y')}) "
                f"истекает срок сдачи отчетов по периоду: «{deadline.title}».\n\n"
                f"Пожалуйста, убедитесь, что все журналы заполнены "
                f"и статусы оплат актуализированы.\n\n"
                f"--- С уважением, Администрация Classbook ---"
            )

            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=None,  # берёт DEFAULT_FROM_EMAIL из settings.py
                    recipient_list=recipient_list,
                    fail_silently=False,
                )
                deadline.is_sent = True
                deadline.save()
                self.stdout.write(
                    self.style.SUCCESS(f"Отправлено '{deadline.title}' → {recipient_list}")
                )
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Ошибка отправки: {e}"))