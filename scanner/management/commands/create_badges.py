from django.core.management.base import BaseCommand
from scanner.models import Badge

class Command(BaseCommand):
    help = 'Creates default badges for the PortGame'

    def handle(self, *args, **options):
        self.stdout.write('Updating default badges...')
        
        badges = [
            {
                'name': 'Port Pioneer', 
                'description': 'Scanned your first open port.', 
                'image_url': 'images/port_pioneer.png'
            },
            {
                'name': 'Critical Hunter', 
                'description': 'Found your first Critical vulnerability.', 
                'image_url': 'images/critical_hunter.png'
            },
            {
                'name': 'First Critical Fix', 
                'description': 'Fixed your first critical vulnerability.', 
                'image_url': 'images/first_fix.png'
            },
            {
                'name': 'Problem Solver', 
                'description': 'Successfully remediated a vulnerability.', 
                'image_url': 'images/problem_solver.png'
            },
        ]

        for badge_data in badges:
            badge, created = Badge.objects.update_or_create(name=badge_data['name'], defaults=badge_data)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Successfully created badge: {badge.name}'))
            else:
                self.stdout.write(f'Badge "{badge.name}" updated.')