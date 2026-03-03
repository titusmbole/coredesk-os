from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from ticket.models import Role, UserProfile


class Command(BaseCommand):
    help = 'Seed admin user and roles'

    def handle(self, *args, **options):
        # Create roles
        self.stdout.write('Creating roles...')
        
        admin_role, created = Role.objects.get_or_create(
            name='admin',
            defaults={'description': 'Administrator with full access'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'  Created role: Admin'))
        else:
            self.stdout.write(f'  Role already exists: Admin')
        
        agent_role, created = Role.objects.get_or_create(
            name='agent',
            defaults={'description': 'Support agent with ticket management access'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'  Created role: Agent'))
        else:
            self.stdout.write(f'  Role already exists: Agent')
        
        # Create admin user
        self.stdout.write('\nCreating admin user...')
        
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@coredeskos.local',
                'first_name': 'System',
                'last_name': 'Admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        
        if created:
            admin_user.set_password('Pass@1234!')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS(f'  Created admin user: admin'))
            self.stdout.write(self.style.WARNING(f'  Default password: Pass@1234!'))
        else:
            self.stdout.write(f'  Admin user already exists')
        
        # Create or update admin profile
        profile, created = UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={'role': admin_role}
        )
        if not created and profile.role != admin_role:
            profile.role = admin_role
            profile.save()
        
        self.stdout.write(self.style.SUCCESS('\nSeeding completed successfully!'))
        self.stdout.write('\nYou can now login with:')
        self.stdout.write(f'  Username: admin')
        self.stdout.write(f'  Password: Pass@1234!')
