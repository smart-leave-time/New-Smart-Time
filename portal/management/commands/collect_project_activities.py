from django.core.management.base import BaseCommand, CommandError

from portal.activities import NEW, collect_activities, failure_text
from portal.models import Project, RunTrigger


class Command(BaseCommand):
    help = (
        "Collect new commits, Jira work, meetings and test runs for the connected projects. "
        "Safe to repeat: activity that was already collected is never added twice."
    )

    def add_arguments(self, parser):
        parser.add_argument("--project", help="Collect one project only, for example PR001.")
        parser.add_argument(
            "--scheduled", action="store_true",
            help="Record the run as started by the schedule. Used by Task Scheduler and cron.",
        )

    def handle(self, *args, **options):
        project = None
        if options["project"] is not None:  # An empty value must not mean every project.
            if not options["project"].strip():
                raise CommandError("--project needs a project ID, for example PR001.")
            project = Project.objects.filter(project_id=options["project"]).first()
            if project is None:
                raise CommandError(f"There is no project {options['project']}.")
        try:
            run = collect_activities(
                project, RunTrigger.SCHEDULED if options["scheduled"] else RunTrigger.COMMAND,
            )
        except Exception as error:
            # The failed run is already recorded. A non-zero exit code tells the scheduler.
            raise CommandError(failure_text(error)) from error

        self.stdout.write(self.style.SUCCESS(
            f"Read {run.read_count} records for {project.project_id if project else 'all projects'}: "
            f"{run.new_count} new, {run.duplicate_count} already collected, {run.invalid_count} invalid, "
            f"{run.unmatched_count} unmatched, {run.skipped_count} skipped."
        ))
        for (group, reason), count in sorted(run.reasons.items()):
            if group != NEW:
                self.stdout.write(f"  {group}: {reason} ({count})")
