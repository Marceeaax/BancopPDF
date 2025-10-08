from django.db import models

class Visit(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField()
    method = models.CharField(max_length=6)
    path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField()
    user_agent = models.TextField(blank=True)
    referrer = models.TextField(blank=True)
    is_secure = models.BooleanField(default=False)
    processing_time_ms = models.FloatField()

    def __str__(self):
        return f"{self.timestamp} {self.ip_address} {self.method} {self.path}"
