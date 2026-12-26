from django.utils import timezone
from rest_framework import serializers

from portfolio.models import ArtField, Artwork
from portfolio.serializers import ArtworkFileSerializer

from .models import Application, ApplicationMaterial, Opportunity


class OpportunitySerializer(serializers.ModelSerializer):
    # nakon objave organizator smije mijenjati samo ova polja (F-010)
    EDITABLE_AFTER_PUBLISH = {
        "address", "latitude", "longitude",   # lokacija
        "deadline",                           # rok za prijavu
        "starts_at", "ends_at",               # vrijeme održavanja
    }

    id =serializers.IntegerField(source="opportunity_id", read_only=True)
    field_name = serializers.CharField(source="field.name", read_only=True)
    organizer_name = serializers.CharField(source="organizer.name", read_only=True)

    field = serializers.PrimaryKeyRelatedField(
        queryset=ArtField.objects.filter(active=True)
    )

    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=-90, max_value=90,
        required=False, allow_null=True,
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=-180, max_value=180,
        required=False, allow_null=True,
    )

    class Meta:
        model = Opportunity
        fields = (
            "id",
            "type",
            "title",
            "description",
            "field",
            "field_name",
            "organizer_name",
            "deadline",
            "address",
            "latitude",
            "longitude",
            "starts_at",
            "ends_at",
            "age_criteria",
            "reward",
            "status",
            "created_at",
            "published_at",
        )
        read_only_fields = ("status", "created_at", "published_at")

    def validate_deadline(self, value):
        if value is None:
            # u pripremi rok smije biti prazan, ali objavljenoj prilici ga ne smije se maknuti
            if self.instance is not None and self.instance.is_published:
                raise serializers.ValidationError("Deadline cannot be removed after publishing.")
            return value
        # nepromijenjen rok se ne provjerava (npr. prilika čiji je rok već istekao)
        if self.instance is not None and value == self.instance.deadline:
            return value
        if value < timezone.localdate():
            raise serializers.ValidationError("Deadline cannot be in the past.")
        return value

    def validate(self, attrs):
        if self.instance is not None:
            self.check_editable(attrs)

        # kod uređivanja (PATCH) stiže samo dio polja pa ostala uzimamo iz postojeće prilike
        def value(name):
            if name in attrs:
                return attrs[name]
            return getattr(self.instance, name, None)

        starts_at, ends_at = value("starts_at"), value("ends_at")

        # vrijeme održavanja ne smije biti u prošlosti (samo ako se zadaje ili mijenja)
        now = timezone.now()
        for name in ("starts_at", "ends_at"):
            new_value = attrs.get(name)
            if new_value is None:
                continue
            if self.instance is not None and new_value == getattr(self.instance, name):
                continue
            if new_value < now:
                raise serializers.ValidationError({name: "Cannot be in the past."})

        if starts_at and ends_at and ends_at < starts_at:
            raise serializers.ValidationError(
                {"ends_at": "Event cannot end before it starts."}
            )

        if (value("latitude") is None) != (value("longitude") is None):
            raise serializers.ValidationError(
                {"latitude": "Latitude and longitude must be set together."}
            )

        return attrs

    def check_editable(self, attrs):
        """F-010: što se smije mijenjati ovisno o statusu."""
        if self.instance.status == Opportunity.Status.FINISHED:
            raise serializers.ValidationError("A finished opportunity can no longer be edited.")

        if self.instance.is_published:
            locked = [
                name for name, new_value in attrs.items()
                if name not in self.EDITABLE_AFTER_PUBLISH
                and getattr(self.instance, name) != new_value
            ]
            if locked:
                raise serializers.ValidationError({
                    name: "Cannot be changed after publishing (only location, deadline and event time can)."
                    for name in locked
                })


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Opportunity.Status.choices)


class DeleteSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


# F-014: razlog odbijanja nije obavezan
class RejectApplicationSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")


# F-015: organizator mora opisati što traži u dopuni
class RequestInfoSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000)


class ApplicationMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationMaterial
        fields = ("name", "url")


# F-015: umjetnik šalje dopunu, barem jedan materijal
class ApplicationMaterialsSerializer(serializers.Serializer):
    materials = ApplicationMaterialSerializer(many=True, allow_empty=False)


# F-012: umjetnik predaje prijavu na priliku
# view mora kroz context poslati priliku ("opportunity") i umjetnika ("artist")
class ApplicationCreateSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="application_id", read_only=True)
    artwork_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False, write_only=True
    )
    materials = ApplicationMaterialSerializer(many=True, required=False)

    class Meta:
        model = Application
        fields = ("id", "message", "artwork_ids", "materials", "status", "submitted_at")
        read_only_fields = ("status", "submitted_at")

    def validate_artwork_ids(self, artwork_ids):
        # dohvatimo sva odabrana djela odjednom, ali samo ona koja su
        # od ovog umjetnika, javna i nisu obrisana
        valid_artworks = Artwork.objects.filter(
            artwork_id__in=artwork_ids,
            artist=self.context["artist"],
            is_public=True,
            deleted_at__isnull=True,
        )
        # ako je neko djelo otpalo, broj se neće poklapati
        # (set makne duplikate ako je isto djelo poslano dvaput)
        if valid_artworks.count() != len(set(artwork_ids)):
            raise serializers.ValidationError("Some artworks do not exist or are not public.")
        return artwork_ids

    def validate(self, attrs):
        opportunity = self.context["opportunity"]
        artist = self.context["artist"]

        if opportunity.status != Opportunity.Status.OPEN:
            raise serializers.ValidationError("This opportunity is not open for applications.")

        if opportunity.deadline and opportunity.deadline < timezone.localdate():
            raise serializers.ValidationError("The application deadline has passed.")

        if Application.objects.filter(opportunity=opportunity, artist=artist).exists():
            raise serializers.ValidationError("You have already applied to this opportunity.")

        return attrs

    def create(self, validated_data):
        application = Application.objects.create(
            opportunity=self.context["opportunity"],
            artist=self.context["artist"],
            message=validated_data.get("message", ""),
        )

        # povezujemo odabrana djela s prijavom
        application.artworks.set(validated_data["artwork_ids"])

        # spremamo dodatne materijale (naziv + link)
        for material in validated_data.get("materials", []):
            ApplicationMaterial.objects.create(
                application=application,
                name=material["name"],
                url=material["url"],
            )

        return application


# F-013: prikaz prijave umjetniku (status i razlog odbijanja)
class ApplicationSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="application_id", read_only=True)
    opportunity_id = serializers.IntegerField(read_only=True)
    opportunity_title = serializers.CharField(source="opportunity.title", read_only=True)
    opportunity_status = serializers.CharField(source="opportunity.status", read_only=True)
    artworks = serializers.SerializerMethodField()
    materials = ApplicationMaterialSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = (
            "id",
            "opportunity_id",
            "opportunity_title",
            "opportunity_status",
            "status",
            "message",
            "rejection_reason",
            "info_request",
            "submitted_at",
            "artworks",
            "materials",
        )

    def get_artworks(self, application):
        artworks = []
        for artwork in application.artworks.all():
            artworks.append({"id": artwork.artwork_id, "title": artwork.title})
        return artworks


class OrganizerApplicationArtworkSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="artwork_id", read_only=True)
    files = ArtworkFileSerializer(many=True, read_only=True)

    class Meta:
        model = Artwork
        fields = ("id", "title", "year_created", "technique", "files")


class OrganizerApplicationMaterialSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="material_id", read_only=True)

    class Meta:
        model = ApplicationMaterial
        fields = ("id", "name", "url")


# F-014: prikaz prijave organizatoru (umjetnik, odabrana djela s datotekama i materijali)
class OrganizerApplicationSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="application_id", read_only=True)
    artist = serializers.SerializerMethodField()
    artworks = serializers.SerializerMethodField()
    materials = OrganizerApplicationMaterialSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = (
            "id",
            "status",
            "message",
            "submitted_at",
            "rejection_reason",
            "info_request",
            "artist",
            "artworks",
            "materials",
        )

    def get_artist(self, application):
        return {"id": application.artist.user_id, "name": str(application.artist)}

    def get_artworks(self, application):
        # djelo koje je administrator uklonio ne prikazuje se ni u prijavi (F-019)
        artworks = [a for a in application.artworks.all() if a.deleted_at is None]
        return OrganizerApplicationArtworkSerializer(artworks, many=True).data
