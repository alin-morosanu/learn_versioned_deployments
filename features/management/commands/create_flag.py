from django.core.management.base import BaseCommand

from features.models import FeatureFlag


class Command(BaseCommand):
    help = "Create a new feature flag"

    def add_arguments(self, parser):
        parser.add_argument("name", type=str, help="Unique flag name")
        parser.add_argument(
            "--description", type=str, default="", help="Flag description"
        )
        parser.add_argument("--enabled", action="store_true", help="Enable immediately")
        parser.add_argument(
            "--strategy",
            type=str,
            choices=["boolean", "percentage", "user_list"],
            default="boolean",
        )
        parser.add_argument(
            "--min-version", type=str, default="", help="Minimum app version"
        )
        parser.add_argument(
            "--rollout", type=int, default=0, help="Rollout percentage (0-100)"
        )

    def handle(self, *args, **options):
        flag, created = FeatureFlag.objects.get_or_create(
            name=options["name"],
            defaults={
                "description": options["description"],
                "enabled": options["enabled"],
                "strategy": options["strategy"],
                "min_version": options["min_version"],
                "rollout_percentage": options["rollout"],
            },
        )

        if created:
            status = "ON" if flag.enabled else "OFF"
            self.stdout.write(
                self.style.SUCCESS(f"Created flag '{flag.name}' [{status}]")
            )
        else:
            self.stdout.write(self.style.WARNING(f"Flag '{flag.name}' already exists."))
