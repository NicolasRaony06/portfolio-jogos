from django.db import models
from django.utils.text import slugify
import unicodedata

def normalize_string(value):
    no_acentuation = "".join(
        c for c in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(c)
    )
    return " ".join(no_acentuation.lower().split())

class BaseModel(models.Model):
    name = models.CharField(max_length=150)
    normalized_name = models.CharField(max_length=150, unique=True, editable=False)
    slug = models.SlugField(max_length=160, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.normalized_name = normalize_string(self.name)
        if not self.slug:
            self.slug = slugify(self.normalized_name)

        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'name' in update_fields:
            kwargs['update_fields'] = {*update_fields, "normalized_name", "slug"}

        super().save(*args, **kwargs)

class Company(BaseModel):
    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name

class Franchise(BaseModel):
    class Meta:
        verbose_name = "Franchise"
        verbose_name_plural = "Franchises"

    def __str__(self):
        return self.name
