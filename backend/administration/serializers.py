from django.db import transaction
from rest_framework import serializers

from opportunities.serializers import OpportunitySerializer
from portfolio.models import ArtField
from portfolio.serializers import ArtworkSerializer
from users.models import ArtistProfile, OrganizerProfile, User
from users.serializers import UserSerializer

from .models import SearchCriterion, SystemSetting


class AdminUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ("is_active", "registered_at")


class AdminArtistProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArtistProfile
        fields = (
            "first_name",
            "last_name",
            "biography",
            "work_description",
            "website_url",
            "social_url",
        )


class AdminOrganizerProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizerProfile
        fields = ("name", "organization_type", "description")


# F-019: admin uređuje javne podatke korisnika; e-mail, uloga i aktivnost ovdje se ne mijenjaju
class AdminUserUpdateSerializer(serializers.ModelSerializer):
    artist_profile = AdminArtistProfileUpdateSerializer(required=False)
    organizer_profile = AdminOrganizerProfileUpdateSerializer(required=False)

    class Meta:
        model = User
        fields = ("display_name", "artist_profile", "organizer_profile")

    def validate(self, attrs):
        user = self.instance
        if "artist_profile" in attrs and not hasattr(user, "artist_profile"):
            raise serializers.ValidationError(
                {"artist_profile": "This user has no artist profile."}
            )
        if "organizer_profile" in attrs and not hasattr(user, "organizer_profile"):
            raise serializers.ValidationError(
                {"organizer_profile": "This user has no organizer profile."}
            )
        return attrs

    @transaction.atomic
    def update(self, user, validated_data):
        for name in ("artist_profile", "organizer_profile"):
            profile_data = validated_data.pop(name, None)
            if profile_data:
                profile = getattr(user, name)
                for field, value in profile_data.items():
                    setattr(profile, field, value)
                profile.save()
        return super().update(user, validated_data)


class AdminOpportunitySerializer(OpportunitySerializer):
    organizer_id = serializers.IntegerField(source="organizer.user_id", read_only=True)
    organizer_active = serializers.BooleanField(source="organizer.user.is_active", read_only=True)
    organizer_approved = serializers.BooleanField(source="organizer.approved", read_only=True)

    class Meta(OpportunitySerializer.Meta):
        fields = OpportunitySerializer.Meta.fields + (
            "organizer_id",
            "organizer_active",
            "organizer_approved",
            "deleted_at",
            "deletion_reason",
        )


class AdminArtworkSerializer(ArtworkSerializer):
    artist_id = serializers.IntegerField(source="artist.user_id", read_only=True)
    artist_name = serializers.CharField(source="artist", read_only=True)

    class Meta(ArtworkSerializer.Meta):
        fields = ArtworkSerializer.Meta.fields + (
            "artist_id",
            "artist_name",
            "deleted_at",
            "deletion_reason",
        )


class RemoveContentSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000)


class AdminArtFieldSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="field_id", read_only=True)

    class Meta:
        model = ArtField
        fields = ("id", "name", "active")


class SearchCriterionSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="criterion_id", read_only=True)

    class Meta:
        model = SearchCriterion
        fields = ("id", "name", "active")


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ("setting_key", "value")

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["setting_key"].read_only = True
        return fields


class MonthlyReportQuerySerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)
