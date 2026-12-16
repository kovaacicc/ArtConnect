from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    ListAPIView,
    ListCreateAPIView,
    RetrieveDestroyAPIView,
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from opportunities.models import Application, Opportunity
from portfolio.models import ArtField, Artwork
from users.models import User

from .models import SearchCriterion, SystemSetting
from .permissions import IsAdmin
from .serializers import (
    AdminArtFieldSerializer,
    AdminArtworkSerializer,
    AdminOpportunitySerializer,
    AdminUserSerializer,
    AdminUserUpdateSerializer,
    MonthlyReportQuerySerializer,
    RemoveContentSerializer,
    SearchCriterionSerializer,
    SystemSettingSerializer,
)


# F-019: admin upravlja samo umjetnicima i organizatorima, ne drugim adminima ni sobom
def managed_users():
    return (
        User.objects.exclude(role=User.Role.ADMIN)
        .exclude(is_superuser=True)
        .select_related("artist_profile", "organizer_profile")
        .prefetch_related("artist_profile__art_fields")
    )


class AdminUserListView(ListAPIView):
    serializer_class = AdminUserSerializer
    permission_classes = [IsAdmin]
    pagination_class = None

    def get_queryset(self):
        queryset = managed_users().order_by("-registered_at")
        params = self.request.query_params

        role = params.get("role")
        if role:
            queryset = queryset.filter(role=role)

        is_active = params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=is_active == "true")

        # F-007.1: ?approved=false daje organizatore koji čekaju odobrenje
        approved = params.get("approved")
        if approved in ("true", "false"):
            queryset = queryset.filter(organizer_profile__approved=approved == "true")

        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(email__icontains=search)
                | Q(display_name__icontains=search)
                | Q(artist_profile__first_name__icontains=search)
                | Q(artist_profile__last_name__icontains=search)
                | Q(organizer_profile__name__icontains=search)
            )
        return queryset


class AdminUserDetailView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    lookup_field = "user_id"

    def get_queryset(self):
        return managed_users()

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdminUserUpdateSerializer
        return AdminUserSerializer

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        user = managed_users().get(pk=kwargs["user_id"])
        return Response(AdminUserSerializer(user).data)


class AdminUserActiveView(APIView):
    permission_classes = [IsAdmin]
    is_active = None

    def post(self, request, user_id):
        user = get_object_or_404(managed_users(), user_id=user_id)
        user.is_active = self.is_active
        user.save(update_fields=["is_active"])
        return Response(AdminUserSerializer(user).data)


# F-007.1: odobreni organizator smije objavljivati prilike
class AdminOrganizerApprovalView(APIView):
    permission_classes = [IsAdmin]
    approved = None

    def post(self, request, user_id):
        user = get_object_or_404(managed_users(), user_id=user_id)
        if not hasattr(user, "organizer_profile"):
            raise ValidationError({"detail": "This user is not an organizer."})
        user.organizer_profile.approved = self.approved
        user.organizer_profile.save(update_fields=["approved"])
        return Response(AdminUserSerializer(user).data)


# F-019: admin uklanja objavljeni sadržaj meko i uz obrazloženje, kao organizator (F-010)
class RemoveContentMixin:
    def destroy(self, request, *args, **kwargs):
        content = self.get_object()
        if content.deleted_at is not None:
            raise ValidationError({"detail": "This content is already removed."})

        serializer = RemoveContentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data["reason"].strip()
        if not reason:
            raise ValidationError({"reason": "A reason is required to remove content."})

        content.deleted_at = timezone.now()
        content.deletion_reason = reason
        content.save(update_fields=["deleted_at", "deletion_reason"])
        return Response(status=status.HTTP_204_NO_CONTENT)


def filter_deleted(queryset, params):
    if params.get("deleted") == "true":
        return queryset.filter(deleted_at__isnull=False)
    return queryset.filter(deleted_at__isnull=True)


def published_opportunities():
    return Opportunity.objects.exclude(
        status=Opportunity.Status.PREPARATION
    ).select_related("organizer__user", "field")


class AdminOpportunityListView(ListAPIView):
    serializer_class = AdminOpportunitySerializer
    permission_classes = [IsAdmin]
    pagination_class = None

    def get_queryset(self):
        params = self.request.query_params
        queryset = filter_deleted(published_opportunities(), params)

        opportunity_status = params.get("status")
        if opportunity_status:
            queryset = queryset.filter(status=opportunity_status)

        organizer = params.get("organizer")
        if organizer and organizer.isdigit():
            queryset = queryset.filter(organizer_id=organizer)

        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(organizer__name__icontains=search)
            )
        return queryset.order_by("-created_at")


class AdminOpportunityDetailView(RemoveContentMixin, RetrieveDestroyAPIView):
    serializer_class = AdminOpportunitySerializer
    permission_classes = [IsAdmin]
    lookup_field = "opportunity_id"

    def get_queryset(self):
        return published_opportunities()


def all_artworks():
    return Artwork.objects.select_related("artist").prefetch_related("files")


class AdminArtworkListView(ListAPIView):
    serializer_class = AdminArtworkSerializer
    permission_classes = [IsAdmin]
    pagination_class = None

    def get_queryset(self):
        params = self.request.query_params
        queryset = filter_deleted(all_artworks(), params)

        artist = params.get("artist")
        if artist and artist.isdigit():
            queryset = queryset.filter(artist_id=artist)

        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(artist__first_name__icontains=search)
                | Q(artist__last_name__icontains=search)
            )
        return queryset.order_by("-artwork_id")


class AdminArtworkDetailView(RemoveContentMixin, RetrieveDestroyAPIView):
    serializer_class = AdminArtworkSerializer
    permission_classes = [IsAdmin]
    lookup_field = "artwork_id"

    def get_queryset(self):
        return all_artworks()


# A-03: područja umjetnosti se ne brišu jer ih koriste portfoliji i prilike, nego deaktiviraju
class AdminArtFieldListCreateView(ListCreateAPIView):
    serializer_class = AdminArtFieldSerializer
    permission_classes = [IsAdmin]
    pagination_class = None
    queryset = ArtField.objects.order_by("name")


class AdminArtFieldDetailView(RetrieveUpdateAPIView):
    serializer_class = AdminArtFieldSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "head", "options"]
    lookup_field = "field_id"
    queryset = ArtField.objects.all()


class SearchCriterionListCreateView(ListCreateAPIView):
    serializer_class = SearchCriterionSerializer
    permission_classes = [IsAdmin]
    pagination_class = None
    queryset = SearchCriterion.objects.order_by("name")


class SearchCriterionDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = SearchCriterionSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    lookup_field = "criterion_id"
    queryset = SearchCriterion.objects.all()


class SystemSettingListCreateView(ListCreateAPIView):
    serializer_class = SystemSettingSerializer
    permission_classes = [IsAdmin]
    pagination_class = None
    queryset = SystemSetting.objects.order_by("setting_key")


class SystemSettingDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = SystemSettingSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    lookup_field = "setting_key"
    queryset = SystemSetting.objects.all()


# F-020: brojevi za odabrani mjesec; bez parametara vraća tekući mjesec
class MonthlyReportView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        today = timezone.localdate()
        serializer = MonthlyReportQuerySerializer(
            data={
                "year": request.query_params.get("year", today.year),
                "month": request.query_params.get("month", today.month),
            }
        )
        serializer.is_valid(raise_exception=True)
        year = serializer.validated_data["year"]
        month = serializer.validated_data["month"]

        registered_artists = User.objects.filter(
            role=User.Role.ARTIST,
            artist_profile__isnull=False,
            registered_at__year=year,
            registered_at__month=month,
        ).count()
        published_opportunities = Opportunity.objects.filter(
            published_at__year=year, published_at__month=month
        ).count()
        submitted_applications = Application.objects.filter(
            submitted_at__year=year, submitted_at__month=month
        ).count()

        return Response(
            {
                "year": year,
                "month": month,
                "registered_artists": registered_artists,
                "published_opportunities": published_opportunities,
                "submitted_applications": submitted_applications,
            }
        )
