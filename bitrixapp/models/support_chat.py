from django.db import models


class NotificationMessage(models.Model):
    message = models.TextField(max_length=2000, verbose_name='Сообщение')
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Уведомление пользователям'
        verbose_name_plural = 'Уведомления пользователям'

    def __str__(self):
        return f'{self.message[:20]} - {self.created_at}'
