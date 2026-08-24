from django.apps import AppConfig


class DjangoCronConfig(AppConfig):
    # django_cron predates DEFAULT_AUTO_FIELD and ships migrations for an
    # implicit AutoField primary key. Pin it here so the project-wide
    # BigAutoField default doesn't generate spurious migrations for it.
    name = 'django_cron'
    default_auto_field = 'django.db.models.AutoField'
