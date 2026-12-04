from django.db import models

from django.conf import settings


class Analysis(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='analyses')
    job_title = models.CharField(max_length=160)
    resume_text = models.TextField()
    job_text = models.TextField()
    score = models.PositiveSmallIntegerField()
    fit_label = models.PositiveSmallIntegerField(null=True, blank=True)
    matched = models.JSONField(default=list)
    missing = models.JSONField(default=list)
    ai_feedback = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

# Create your models here.
