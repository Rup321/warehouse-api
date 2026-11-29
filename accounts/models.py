from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Extends the built-in Django User with the warehouse role.

    We keep auth.User for password handling/login machinery and attach
    role as a separate one-to-one model rather than a custom user model,
    since the brief's three roles map to a single extra field and a
    custom AUTH_USER_MODEL swap buys nothing here.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        AUDITOR = "AUDITOR", "Auditor"
        TECHNICIAN = "TECHNICIAN", "Technician"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(max_length=20, choices=Role.choices)

    def __str__(self):
        return f"{self.user.username} ({self.role})"
