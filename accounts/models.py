from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django_cryptography.fields import encrypt



class UserSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='settings')
    openai_api_key = encrypt(models.TextField(blank=True, null=True))
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Settings"

@receiver(post_save, sender=User)
def create_user_settings(sender, instance, created, **kwargs):
    """Create a UserSettings instance for a new user."""
    if created:
        UserSettings.objects.create(user=instance)
