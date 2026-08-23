# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models, migrations


class Migration(migrations.Migration):

    dependencies = [
        ('groceries', '0008_websockettoken'),
    ]

    operations = [
        migrations.AlterField(
            model_name='websockettoken',
            name='active',
            field=models.BooleanField(default=True),
        ),
        # Converted from AlterIndexTogether (removed in Django 5.1); name is the
        # one index_together originally generated for this table.
        migrations.AddIndex(
            model_name='websockettoken',
            index=models.Index(
                fields=['shopper', 'active'],
                name='groceries_w_shopper_16baf6_idx',
            ),
        ),
    ]
