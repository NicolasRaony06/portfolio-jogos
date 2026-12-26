from django.test import TestCase
from django.db import IntegrityError, transaction
from .models import Company, Franchise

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