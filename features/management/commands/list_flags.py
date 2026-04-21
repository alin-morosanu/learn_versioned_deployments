from django.core.management.base import BaseCommand

from features.models import FeatureFlag


class Command(BaseCommand):
    help = "List all feature flags and their status"

    def add_arguments(self, parser):
        parser.add_argument(
            "--enabled-only",
            action="store_true",
            help="Show only enabled flags",
        )

    def handle(self, *args, **options):
        flags = FeatureFlag.objects.all()
        if options["enabled_only"]:
            flags = flags.filter(enabled=True)

        if not flags.exists():
            self.stdout.write(self.style.WARNING("No feature flags found."))
            return

        self.stdout.write(
            f"\n{'Name':<25} {'Enabled':<10} {'Strategy':<15} {'Min Version':<12} {'Rollout %'}"
        )
        self.stdout.write("-" * 75)

        for flag in flags:
            status = (
                self.style.SUCCESS("ON") if flag.enabled else self.style.ERROR("OFF")
            )
            self.stdout.write(
                f"{flag.name:<25} {status:<19} {flag.get_strategy_display():<15} "
                f"{flag.min_version or '-':<12} {flag.rollout_percentage}%"
            )
        self.stdout.write("")
