from django.core.management.base import BaseCommand, CommandError

from features.models import FeatureFlag


class Command(BaseCommand):
    help = "Toggle a feature flag on or off"

    def add_arguments(self, parser):
        parser.add_argument("name", type=str, help="Feature flag name")
        parser.add_argument(
            "state",
            type=str,
            choices=["on", "off"],
            help="Set flag to 'on' or 'off'",
        )

    def handle(self, *args, **options):
        name = options["name"]
        state = options["state"] == "on"

        try:
            flag = FeatureFlag.objects.get(name=name)
        except FeatureFlag.DoesNotExist:
            raise CommandError(f"Feature flag '{name}' does not exist.")

        flag.enabled = state
        flag.save(update_fields=["enabled", "updated_at"])

        status = self.style.SUCCESS("ON") if state else self.style.ERROR("OFF")
        self.stdout.write(f"Feature flag '{name}' is now {status}")
