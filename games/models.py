from django.db import models
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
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
            kwargs['update_fields'] = {*update_fields, "normalized_name"}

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
    parent = models.ForeignKey('Game', related_name='children', on_delete=models.PROTECT, null=True, blank=True)
    companies = models.ManyToManyField('Company', related_name='games', through='GameCredit')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    ALLOWED_PARENTS = {
        Content.GAME: {Content.COLLECTION},
        Content.EXPANSION: {Content.GAME},
        Content.MODE: {Content.GAME},
        Content.COLLECTION: set()
    }

    class Meta:
        verbose_name = "Game"
        verbose_name_plural = "Games"

    def clean(self):
        if self.pk:
            old_content_type = Game.objects.filter(pk=self.pk).values_list('content_type', flat=True).first()
            if old_content_type is not None and self.content_type != old_content_type:
                if self.children.exists() or self.parent is not None:
                    raise ValidationError({
                        'content_type': ValidationError(
                            _("Não é possível alterar o tipo de conteúdo enquanto houver um pai ou itens filhos vinculados."),
                        )
                    })

        if self.parent is not None:
            if self.parent.content_type not in self.ALLOWED_PARENTS.get(self.content_type, set()):
                raise ValidationError({
                    'parent': ValidationError(
                        _("%(content_type)s não pode ter um pai do tipo %(parent_type)s."),
                        params={'content_type': self.content_type, 'parent_type': self.parent.content_type}
                    )
                })
   
            if self.pk:
                if self.parent_id == self.pk:
                    raise ValidationError({
                        'parent': ValidationError(
                            _("%(content_type)s não pode se autorreferenciar como pai."),
                            params={'content_type': self.content_type}
                        )
                    })

                current = self.parent
                visited = set()
                while current is not None:
                    if current.pk == self.pk:
                        raise ValidationError(
                            {'parent': _("Não é permitido criar um ciclo na hierarquia.")}
                        )
                    if current.pk in visited:
                        break
                    visited.add(current.pk)
                    current = current.parent

        return super().clean()

    def save(self, *args, **kwargs):
        self.normalized_title = normalize_string(self.title)
        if not self.slug:
            self.slug = slugify(self.normalized_title)

        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'title' in update_fields:
            kwargs['update_fields'] = {*update_fields, "normalized_title"}

        super().save(*args, **kwargs)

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