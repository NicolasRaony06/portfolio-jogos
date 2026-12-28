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

class Game(models.Model):
    class Content(models.TextChoices):
        GAME = "GAME", "Jogo"
        EXPANSION = "EXPANSION", "Expansão"
        MODE = "MODE", "Modo"
        COLLECTION = "COLLECTION", "Coleção"

    class Status(models.TextChoices):
        UNKNOWN = "UNKNOWN", "Não definido"
        PLAYING = "PLAYING", "Jogando"
        COMPLETED = "COMPLETED", "Concluído"
        PAUSED = "PAUSED", "Pausado"
        DROPPED = "DROPPED", "Abandonado"
        PLAYED = "PLAYED", "Jogado"

    title = models.CharField(max_length=200)
    normalized_title = models.CharField(max_length=200, unique=True, editable=False)
    slug = models.SlugField(max_length=200, unique=True, editable=False)
    description = models.TextField(null=True, blank=True)
    content_type = models.CharField(max_length=10, choices=Content)
    status = models.CharField(max_length=9, choices=Status, default=Status.UNKNOWN)
    franchise = models.ForeignKey('Franchise', related_name='games', on_delete=models.PROTECT, null=True, blank=True)
    parent = models.ForeignKey('Game', related_name='parent_game', on_delete=models.PROTECT, null=True, blank=True)
    companies = models.ManyToManyField('Company', related_name='games', through='GameCredit')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Game"
        verbose_name_plural = "Games"

    def save(self, *args, **kwargs):
        self.normalized_title = normalize_string(self.title)
        if not self.slug:
            self.slug = slugify(self.normalized_title)

        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'title' in update_fields:
            kwargs['update_fields'] = {*update_fields, "normalized_title"}

        super().save(**args, **kwargs)

    def __str__(self):
        return self.title

class GameCredit(models.Model):
    class Role(models.TextChoices):
        DEVELOPER = "DEVELOPER", "Desenvolvedora"
        PUBLISHER = "PUBLISHER", "Publicadora"
        UNSPECIFIED = "UNSPECIFIED", "Não confirmado"

    game = models.ForeignKey('Game', on_delete=models.CASCADE)
    company = models.ForeignKey('Company', on_delete=models.CASCADE)
    role = models.CharField(max_length=11, choices=Role)

    class Meta:
        verbose_name = "Game credit"
        verbose_name_plural = "Game credits"

        constraints = [
            models.UniqueConstraint(
                fields=['game', 'company', 'role'],
                name="unique_game_credit"
            )
        ]