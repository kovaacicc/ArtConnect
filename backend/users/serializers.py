from rest_framework import serializers

from portfolio.models import ArtField
from portfolio.serializers import ArtFieldSerializer

from .models import ArtistProfile, OrganizerProfile, User
from .helpers import is_registration_complete



class ArtistProfileSerializer(serializers.ModelSerializer):
    art_fields = ArtFieldSerializer(many=True, read_only=True)  # pretvorimo art_fields u listu dictova

    class Meta:
        model = ArtistProfile
        fields = (
            "first_name",
            "last_name",
            "biography",
            "work_description",
            "website_url",
            "social_url",
            "portfolio_public",
            "art_fields",
        )


class OrganizerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizerProfile
        fields = ("name", "organization_type", "description", "approved")


class UserSerializer(serializers.ModelSerializer):
    """Response za GET /api/users/me/."""

    id = serializers.IntegerField(source="user_id", read_only=True)
    registration_complete = serializers.SerializerMethodField() # za SerializerMethodField() DRF traži metodu definiranu u ovoj klasi koja počinje sa get_ 
                                                                # i onda se prepiše ime varijablje od lijevo u koju spremamo rezultat: 
                                                                # get_registration_complete, što je ime metode koja se poziva
    artist_profile = ArtistProfileSerializer(read_only=True, allow_null=True)
    organizer_profile = OrganizerProfileSerializer(read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "display_name",
            "role",
            "registration_complete",
            "artist_profile",
            "organizer_profile",
        )

    def get_registration_complete(self, user):
        return is_registration_complete(user)


class RegisterSerializer(serializers.Serializer):
    """Request body za POST /api/users/me/register/."""

    # POST register dolazi na backend i prvo radi validaciju podataka tako da se definiraju ovu seralizeri sa nekim uvjetima i pretvara ih u py datu
    role = serializers.ChoiceField(
        choices=[User.Role.ARTIST.value, User.Role.ORGANIZER.value]
    )
    display_name = serializers.CharField(required=False, max_length=150)

    # artist fieldovi
    first_name = serializers.CharField(required=False, max_length=100)
    last_name = serializers.CharField(required=False, max_length=100)
    biography = serializers.CharField(required=False, allow_blank=True)
    work_description = serializers.CharField(required=False, allow_blank=True)
    website_url = serializers.URLField(required=False, allow_blank=True)
    social_url = serializers.URLField(required=False, allow_blank=True)
    portfolio_public = serializers.BooleanField(default=False)
    art_fields = serializers.PrimaryKeyRelatedField(
        many=True,
        required=False,
        queryset=ArtField.objects.filter(active=True),
    )

    
    # organizer fieldovi
    name = serializers.CharField(required=False, max_length=200)
    organization_type = serializers.CharField(
        required=False, allow_blank=True, max_length=100
    )
    description = serializers.CharField(required=False, allow_blank=True)

    # provjerava podatake koje backend dobi POST-om regeister nakon validacije serijalizera
    def validate(self, attrs):
        if attrs["role"] == User.Role.ARTIST:
            errors = {
                field: "This field is required for artists."
                for field in ("first_name", "last_name")
                if not attrs.get(field)
            }
            if not attrs.get("art_fields"):
                errors["art_fields"] = "Choose at least one art field."
            if errors:
                raise serializers.ValidationError(errors)
        else:
            if not attrs.get("name"):
                raise serializers.ValidationError(
                    {"name": "This field is required for organizers."}
                )
        return attrs


class PublicOrganizerListSerializer(serializers.ModelSerializer):
    """GET /api/users/organizers/"""

    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = OrganizerProfile
        fields = ("id", "name", "organization_type", "description")


class PublicOrganizerSerializer(serializers.ModelSerializer):
    """GET /api/users/organizers/<id>/"""

    id = serializers.IntegerField(source="pk", read_only=True)
    opportunities = serializers.SerializerMethodField()

    class Meta:
        model = OrganizerProfile
        fields = ("id", "name", "organization_type", "description", "opportunities")

    def get_opportunities(self, profile):
        
        from opportunities.models import Opportunity

        opportunities = (
            profile.opportunities.filter(deleted_at__isnull=True)
            .exclude(status=Opportunity.Status.PREPARATION)  
            .select_related("field")
            .order_by("-created_at")
        )
        return [
            {
                "id": opportunity.opportunity_id,
                "title": opportunity.title,
                "type": opportunity.type,
                "status": opportunity.status,
                "deadline": opportunity.deadline,
                "field": ArtFieldSerializer(opportunity.field).data,
            }
            for opportunity in opportunities
        ]