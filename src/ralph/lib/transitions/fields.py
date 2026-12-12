# -*- coding: utf-8 -*-
from django.db import models

from ralph.lib.dj_choices import Choices


class TransitionField(models.PositiveBigIntegerField):
    def __init__(self, *args, **kwargs):
        choices = kwargs.get("choices")
        # Django normalizes field.choices to a list. Keep Ralph's lookup API
        # separately without changing the schema or serialized choice values.
        if isinstance(choices, Choices):
            self.choice_class = type(choices)
        super().__init__(*args, **kwargs)
