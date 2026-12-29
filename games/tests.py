from django.test import TestCase
from django.db import IntegrityError, transaction
from .models import Company, Franchise, Game, GameCredit

# Create your tests here.
class BaseModelBehaviorMixin:
    model = None

    def test_creation(self):
        obj = self.model.objects.create(name="Rockstar Games")

        self.assertIsNotNone(obj.pk)

    def test_normalized_name_and_slug_generation(self):
        obj = self.model.objects.create(name="  Rockstar Gamés ")

        self.assertEqual(obj.normalized_name, "rockstar games")
        self.assertEqual(obj.slug, "rockstar-games")

    def test_duplicate_creation(self):
        self.model.objects.create(name="Rockstar Games")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.model.objects.create(name="rockstar games")

    def test_update_name(self):
        obj = self.model.objects.create(name="Rockstar Nort")
        obj.name = "Rockstar North"
        obj.save(update_fields=['name'])

        obj.refresh_from_db()
        self.assertEqual(obj.name, "Rockstar North")
        self.assertEqual(obj.normalized_name, "rockstar north")
        self.assertEqual(obj.slug, "rockstar-nort")

class CompanyModelBehaviorTest(BaseModelBehaviorMixin, TestCase):
    model = Company

class FranchiseModelBehaviorTest(BaseModelBehaviorMixin, TestCase):
    model = Franchise

class GameModelBehaviorTest(TestCase):
    def test_creation(self):
        game = Game.objects.create(
                title="GTA IV",
                content_type="GAME",
            )

        self.assertIsNotNone(game.pk)
        self.assertEqual(game.status, Game.Status.UNKNOWN)

    def test_normalized_title_and_slug_generation(self):
        game = Game.objects.create(
                title="  GTÁ IV ",
                content_type="GAME",
            )

        self.assertEqual(game.normalized_title, "gta iv")
        self.assertEqual(game.slug, "gta-iv")

    def test_duplicate_creation(self):
        Game.objects.create(
            title="GTA IV",
            content_type=Game.Content.GAME,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Game.objects.create(
                    title=" gtá   iv",
                    content_type="GAME",
                )

    def test_franchise_relationship(self):
        franchise = Franchise.objects.create(name="Grand Theft Auto")
        game = Game.objects.create(
                title="GTA IV",
                content_type="GAME",
                franchise=franchise
            )

        self.assertIn(game, franchise.games.all())

    def test_update_title(self):
        game = Game.objects.create(
                title="GTA IV",
                content_type="GAME",
            )
        game.title = "GTA 4"
        game.save(update_fields=['title'])

        game.refresh_from_db()  
        self.assertEqual(game.title, "GTA 4")
        self.assertEqual(game.normalized_title, "gta 4")
        self.assertEqual(game.slug, "gta-iv")