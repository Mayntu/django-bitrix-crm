from django.db import models


class Deal(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE)
    bx_id = models.IntegerField(blank=True, null=True)
    title = models.CharField(max_length=1000, blank=True)
    assigned_by_id = models.IntegerField(blank=True, null=True)
    additional_info = models.JSONField(blank=True)

    class Meta:
        pass

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'
