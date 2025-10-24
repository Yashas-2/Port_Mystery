from django.core.management.base import BaseCommand
from scanner.models import Badge

class Command(BaseCommand):
    help = 'Creates default badges for the Mystery Arena games'

    def handle(self, *args, **options):
        self.stdout.write('Updating game badges...')
        
        game_badges = [
            {
                'name': 'Treasure Hunter',
                'description': 'Score 100+ points in Bubble Pop.',
                'image_url': 'images/treasure_hunter.png'
            },
            {
                'name': 'Elite Warrior',
                'description': 'Hit 50 dangerous bubbles in Bubble Pop.',
                'image_url': 'images/elite_warrior.png'
            },
            {
                'name': '1st Quester',
                'description': 'Survive the full 60 seconds in Bubble Pop.',
                'image_url': 'images/first_quester.png' # You'll need to create this image
            },
        ]

        for badge_data in game_badges:
            badge, created = Badge.objects.update_or_create(name=badge_data['name'], defaults=badge_data)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Successfully created game badge: {badge.name}'))
            else:
                self.stdout.write(f'Game badge "{badge.name}" updated.')

        self.stdout.write(self.style.SUCCESS('Game badges are up to date.'))