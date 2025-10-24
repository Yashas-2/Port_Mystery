import json
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

class UserGameProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='game_profile') 
    packet_sniper_highscore = models.IntegerField(default=0)
    def __str__(self):
        return f"{self.user.username}'s Game Profile"
    
@receiver(post_save, sender=User)
def create_user_game_profile(sender, instance, created, **kwargs):
    if created:
        UserGameProfile.objects.create(user=instance)

class ScanResult(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="scans")
    target = models.CharField(max_length=255)
    port = models.PositiveIntegerField()
    is_open = models.BooleanField(default=False)
    service_name = models.CharField(max_length=128, blank=True)
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    score_awarded = models.IntegerField(default=0)

    # New fields for the game
    status = models.CharField(max_length=32, blank=True, default="Full safe")
    vulnerabilities = models.TextField(blank=True)  # Storing as JSON string
    remediation_status = models.TextField(blank=True)  # Storing as JSON string

    def __str__(self):
        return f"{self.target}:{self.port} open={self.is_open} [{self.status}]"

    def get_vulnerabilities(self):
        if self.vulnerabilities:
            return json.loads(self.vulnerabilities)
        return []

    def get_remediation_status(self):
        if self.remediation_status:
            return json.loads(self.remediation_status)
        return {}

    def get_vulnerabilities_with_status(self):
        vulnerabilities = self.get_vulnerabilities()
        remediation_status = self.get_remediation_status()
        
        if not vulnerabilities:
            return []
            
        result = []
        for i, vuln in enumerate(vulnerabilities):
            status_list = remediation_status.get(str(i), [])
            steps_with_status = []
            for j, step_text in enumerate(vuln.get('remediation_steps', [])):
                steps_with_status.append({
                    'text': step_text,
                    'done': status_list[j] if j < len(status_list) else False
                })
            
            result.append({
                'name': vuln['name'],
                'steps': steps_with_status
            })
        return result

class Badge(models.Model):
    name = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    image_url = models.CharField(max_length=255, blank=True) # Path to the badge image
    icon = models.CharField(max_length=64, blank=True) # for font-awesome icon class
    users = models.ManyToManyField(User, related_name='badges', blank=True)

    def __str__(self):
        return self.name

class ScanHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    target = models.CharField(max_length=255)
    date = models.DateTimeField(auto_now_add=True)
    results_json = models.JSONField()

    def __str__(self):
        return f"Scan for {self.target} by {self.user.username} on {self.date}"

    def get_results(self):
        return self.results_json
