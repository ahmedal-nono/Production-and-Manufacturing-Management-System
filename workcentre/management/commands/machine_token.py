"""Create or rotate the API token of a machine service account.

Usage:
    python manage.py machine_token --machine FM-HAMMER-01
    python manage.py machine_token --machine FM-HAMMER-01 --rotate

The token is printed once to the console; never commit it or paste it into
config.yaml. The gateway stores it in its own secret store.
"""

from django.core.management.base import BaseCommand, CommandError
from rest_framework.authtoken.models import Token

from administration.models import Role, User
from workcentre.models import Machine


class Command(BaseCommand):
    help = 'Create or rotate the API token used by a machine gateway.'

    def add_arguments(self, parser):
        parser.add_argument('--machine', required=True, help='Machine code')
        parser.add_argument('--rotate', action='store_true',
                            help='Delete the current token and issue a new one')

    def handle(self, *args, **options):
        try:
            machine = Machine.objects.get(code=options['machine'])
        except Machine.DoesNotExist:
            raise CommandError(f"unknown machine: {options['machine']}")

        role, _ = Role.objects.get_or_create(name='machine')
        email = f'machine-{machine.code.lower()}@fpms.local'
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User(email=email, full_name=f'Machine {machine.code}',
                        role=role, account_status=True)
            user.set_unusable_password()
            user.save()
        else:
            fields = []
            if user.role_id != role.id:
                user.role = role
                fields.append('role')
            if not user.is_active:
                user.is_active = True
                fields.append('is_active')
            if fields:
                user.save(update_fields=fields)
        if machine.service_user_id != user.id:
            machine.service_user = user
            machine.save(update_fields=['service_user'])

        if options['rotate']:
            Token.objects.filter(user=user).delete()
        token, _ = Token.objects.get_or_create(user=user)

        self.stdout.write(self.style.SUCCESS(
            f'machine {machine.code} -> user {email}'))
        self.stdout.write(token.key)
