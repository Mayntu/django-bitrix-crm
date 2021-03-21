from django.db import models


class Company(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE)
    bx_id = models.IntegerField(blank=True, null=True)
    title = models.CharField(max_length=1000, blank=True)

    class Meta:
        unique_together = ['integration', 'bx_id']

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Deal(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE)
    bx_id = models.IntegerField(blank=True, null=True)
    title = models.CharField(max_length=1000, blank=True)
    assigned_by_id = models.IntegerField(blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        unique_together = ['integration', 'bx_id']

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'
