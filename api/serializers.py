# api/serializers.py
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Website,
    Listing,
    PriceHistory,
    Comparison,
    UserProfile,
    SearchQuery,
    PriceAlert,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]
        read_only_fields = ["id"]


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = UserProfile
        fields = ["user", "phone_number", "address", "created_at"]
        read_only_fields = ["created_at"]



class WebsiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Website
        fields = ["id", "name", "base_url", "logo_url", "is_active"]
        read_only_fields = ["id"]



class PriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceHistory
        fields = ["id", "price", "currency", "created_at"]
        read_only_fields = ["id", "created_at"]



class ListingSerializer(serializers.ModelSerializer):
    """
    Main serializer for a single site listing.
    - `prices` is provided as an array of length 1 for frontend compatibility
      (so code expecting product.prices will still work).
    """
    prices = serializers.SerializerMethodField()
    history = PriceHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Listing
        fields = [
            "id",
            "external_id",
            "name",
            "name_norm",
            "brand",
            "category",
            "model_number",
            "price",
            "currency",
            "website",
            "product_url",
            "image_url",
            "availability",
            "stock_status",
            "tokens",
            "numbers",
            "source_file",
            "created_at",
            "updated_at",
            # compatibility
            "prices",
            "history",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_prices(self, obj):
        """
        Provide a 'prices' array with site metadata so frontend that expects
        a prices list for each product continues to work.
        """
        p = {
            "website": obj.website,
            "price": float(obj.price) if obj.price is not None else None,
            "product_url": obj.product_url,
            "image_url": obj.image_url,
            "availability": obj.availability,
            "stock_status": obj.stock_status,
        }
        return [p]



class ComparisonSerializer(serializers.ModelSerializer):
    listings = ListingSerializer(many=True, read_only=True)
    listing_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )

    class Meta:
        model = Comparison
        fields = ["id", "name", "listings", "listing_ids", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        listing_ids = validated_data.pop("listing_ids", [])
        comp = Comparison.objects.create(**validated_data)
        if listing_ids:
            comp.listings.set(listing_ids)
        return comp

    def update(self, instance, validated_data):
        listing_ids = validated_data.pop("listing_ids", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if listing_ids is not None:
            instance.listings.set(listing_ids)
        return instance



class SearchQuerySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchQuery
        fields = ["id", "query", "category", "created_at"]
        read_only_fields = ["id", "created_at"]


class PriceAlertSerializer(serializers.ModelSerializer):
    listing = ListingSerializer(read_only=True)
    listing_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = PriceAlert
        fields = ["id", "listing", "listing_id", "target_price", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        listing_id = validated_data.pop("listing_id", None)
        if listing_id:
            try:
                listing = Listing.objects.get(pk=listing_id)
            except Listing.DoesNotExist:
                raise serializers.ValidationError({"listing_id": "Listing not found"})
            validated_data["listing"] = listing
        return super().create(validated_data)

    def update(self, instance, validated_data):
        listing_id = validated_data.pop("listing_id", None)
        if listing_id:
            try:
                listing = Listing.objects.get(pk=listing_id)
            except Listing.DoesNotExist:
                raise serializers.ValidationError({"listing_id": "Listing not found"})
            instance.listing = listing
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        return instance
