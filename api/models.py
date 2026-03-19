# api/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Website(models.Model):
    name = models.CharField(max_length=100, unique=True)
    base_url = models.URLField(blank=True, null=True)
    logo_url = models.URLField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Listing(models.Model):
    """
    One row per site listing. This mirrors the flattened combined.json entry:
      {
        "id": ...,
        "name": "...",
        "name_norm": "...",
        "brand": "...",
        "category": "...",
        "price": 1234.0,
        "website": "...",           # free-text or Website FK if you prefer
        "product_url": "...",
        "image_url": "...",
        "availability": "...",
        "tokens": [...],
        "numbers": [...],
        "_source_file": "mdcomputer.json"
      }
    """
    external_id = models.CharField(max_length=200, blank=True, null=True,
                                   help_text="Optional id from source if present")
    name = models.CharField(max_length=500, db_index=True)
    name_norm = models.CharField(max_length=500, blank=True, db_index=True,
                                 help_text="Normalized lowercase name for faster searches")
    brand = models.CharField(max_length=150, blank=True, db_index=True)
    category = models.CharField(max_length=120, blank=True, db_index=True)
    model_number = models.CharField(max_length=200, blank=True, null=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=8, default="INR", blank=True)
    website = models.CharField(max_length=150, db_index=True,
                               help_text="Site name (e.g., mdcomputers, primeabgb). Not a strict FK.")
    product_url = models.URLField(blank=True, null=True)
    image_url = models.URLField(blank=True, null=True)
    availability = models.CharField(max_length=80, blank=True, default="Unknown")
    stock_status = models.CharField(max_length=80, blank=True, default="")
    tokens = models.JSONField(default=list, blank=True,
                              help_text="Tokenized name for search (list of strings)")
    numbers = models.JSONField(default=list, blank=True,
                               help_text="Numeric/model-like tokens extracted from name")
    source_file = models.CharField(max_length=200, blank=True, null=True,
                                   help_text="Source JSON filename (helpful for debugging)")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["name_norm"]),
            models.Index(fields=["brand"]),
            models.Index(fields=["category"]),
            models.Index(fields=["website"]),
        ]


    def __str__(self):
        return f"{self.brand or ''} {self.name}".strip()

class PriceHistory(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="history")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=8, default="INR", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.listing.name} - {self.price} @ {self.created_at}"


class SearchQuery(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    query = models.CharField(max_length=300)
    category = models.CharField(max_length=120, blank=True, help_text="Optional free-text category filter")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.query} - {self.created_at}"


class PriceAlert(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="alerts")
    target_price = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        # optionally prevent duplicate alerts per user/listing
        unique_together = ("user", "listing")

    def __str__(self):
        return f"{self.user.username} - {self.listing.name} - {self.target_price}"


class Comparison(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=150, default="My Comparison")
    listings = models.ManyToManyField(Listing, related_name="comparisons")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.user.username}'s {self.name}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=25, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"
