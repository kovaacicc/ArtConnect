from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import (
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from portfolio.permissions import IsArtist

from .models import Application, ApplicationMaterial, Opportunity
from .permissions import IsOrganizer
from .serializers import (
    ApplicationCreateSerializer,
    ApplicationMaterialsSerializer,
    ApplicationSerializer,
    DeleteSerializer,
    OpportunitySerializer,
    OrganizerApplicationSerializer,
    RejectApplicationSerializer,
    RequestInfoSerializer,
    StatusChangeSerializer,
)

# F-019, F-007.1: drugima se ne prikazuju prilike blokiranog ili neodobrenog organizatora
VISIBLE_ORGANIZER = Q(organizer__user__is_active=True, organizer__approved=True)


class OpportunityListCreateView(ListCreateAPIView):
    serializer_class = OpportunitySerializer
    pagination_class = None

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsOrganizer()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return (
            Opportunity.objects.filter(VISIBLE_ORGANIZER, deleted_at__isnull=True)
            .exclude(status=Opportunity.Status.PREPARATION)
            .select_related("organizer", "field")
            .order_by("-created_at")
        )

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user.organizer_profile)


class MyOpportunityListView(ListAPIView):
    serializer_class = OpportunitySerializer
    permission_classes = [IsOrganizer]
    pagination_class = None

    def get_queryset(self):
        return (
            Opportunity.objects.filter(
                organizer=self.request.user.organizer_profile, deleted_at__isnull=True
            )
            .select_related("organizer", "field")
            .order_by("-created_at")
        )


class OpportunityDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = OpportunitySerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]  # bez PUT
    lookup_field = "opportunity_id"

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsOrganizer()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Opportunity.objects.filter(deleted_at__isnull=True).select_related(
            "organizer", "field"
        )
        if self.request.method in ("PATCH", "DELETE"):
            # mijenjati i brisati smije samo vlasnik
            return queryset.filter(organizer=self.request.user.organizer_profile)
        return queryset.filter(
            (~Q(status=Opportunity.Status.PREPARATION) & VISIBLE_ORGANIZER)
            | Q(organizer_id=self.request.user.pk)
        )

    def destroy(self, request, *args, **kwargs):
        opportunity = self.get_object()

        if not opportunity.is_published:
            # nacrt nitko nije vidio pa ga brišemo stvarno
            opportunity.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = DeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data["reason"].strip()
        if not reason:
            raise ValidationError(
                {"reason": "A reason is required to delete a published opportunity."}
            )

        opportunity.deleted_at = timezone.now()
        opportunity.deletion_reason = reason
        opportunity.save(update_fields=["deleted_at", "deletion_reason"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class OpportunityStatusView(APIView):
    permission_classes = [IsOrganizer]

    def post(self, request, opportunity_id):
        opportunity = get_object_or_404(
            Opportunity,
            opportunity_id=opportunity_id,
            organizer=request.user.organizer_profile,
            deleted_at__isnull=True,
        )

        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        if not opportunity.can_transition_to(new_status):
            raise ValidationError(
                {"status": f"Cannot change status from '{opportunity.status}' to '{new_status}'."}
            )

        if new_status == Opportunity.Status.OPEN:
            self.check_can_open(request.user, opportunity)

        opportunity.status = new_status
        update_fields = ["status"]
        if new_status == Opportunity.Status.OPEN and opportunity.published_at is None:
            opportunity.published_at = timezone.now()
            update_fields.append("published_at")
        opportunity.save(update_fields=update_fields)
        return Response(OpportunitySerializer(opportunity).data)

    @staticmethod
    def check_can_open(user, opportunity):
        if not user.organizer_profile.approved:
            raise PermissionDenied(
                "Your organizer account has not been approved by an administrator yet."
            )

        errors = {}
        if not opportunity.description.strip():
            errors["description"] = "Required to open applications."
        if opportunity.deadline is None:
            errors["deadline"] = "Required to open applications."
        elif opportunity.deadline < timezone.localdate():
            errors["deadline"] = "Deadline is in the past; change it before opening applications."
        if errors:
            raise ValidationError(errors)


# F-012: umjetnik se prijavljuje na priliku (POST)
# F-014: organizator pregledava prijave na svoju priliku (GET)
class OpportunityApplyView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsOrganizer()]
        return [IsArtist()]

    def get(self, request, opportunity_id):
        # prijave smije vidjeti samo vlasnik prilike; za tuđu priliku 404
        opportunity = get_object_or_404(
            Opportunity,
            opportunity_id=opportunity_id,
            organizer=request.user.organizer_profile,
            deleted_at__isnull=True,
        )
        applications = (
            opportunity.applications.select_related("artist")
            .prefetch_related("artworks__files", "materials")
            .order_by("-submitted_at")
        )
        return Response(OrganizerApplicationSerializer(applications, many=True).data)

    def post(self, request, opportunity_id):
        # umjetnik se može prijaviti samo na priliku koju vidi na popisu prilika
        visible_opportunities = Opportunity.objects.filter(
            VISIBLE_ORGANIZER, deleted_at__isnull=True
        ).exclude(status=Opportunity.Status.PREPARATION)
        opportunity = get_object_or_404(visible_opportunities, opportunity_id=opportunity_id)

        serializer = ApplicationCreateSerializer(
            data=request.data,
            context={"opportunity": opportunity, "artist": request.user.artist_profile},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# F-013: umjetnik vidi svoje prijave i njihov status
class MyApplicationListView(ListAPIView):
    serializer_class = ApplicationSerializer
    permission_classes = [IsArtist]
    pagination_class = None

    def get_queryset(self):
        return (
            Application.objects.filter(artist=self.request.user.artist_profile)
            .select_related("opportunity")
            # djela i materijale svih prijava dohvaćamo odjednom (2 upita),
            # inače bi se za svaku prijavu posebno išlo u bazu
            .prefetch_related("artworks", "materials")
            .order_by("-submitted_at")
        )


# F-014, F-015: organizator prihvaća, odbija ili traži dopunu prijave
class ApplicationDecisionView(APIView):
    permission_classes = [IsOrganizer]
    decision = None  # "accept", "reject" ili "request_info"

    # o prijavama se odlučuje dok je prilika otvorena, zatvorena ili u odabiru
    DECISION_OPPORTUNITY_STATUSES = {
        Opportunity.Status.OPEN,
        Opportunity.Status.CLOSED,
        Opportunity.Status.SELECTION,
    }
    # prihvaćena i odbijena prijava su konačne; dopuna se ne traži dok se već čeka
    ALLOWED_FROM = {
        "accept": {Application.Status.SUBMITTED, Application.Status.IN_REVIEW, Application.Status.NEEDS_INFO},
        "reject": {Application.Status.SUBMITTED, Application.Status.IN_REVIEW, Application.Status.NEEDS_INFO},
        "request_info": {Application.Status.SUBMITTED, Application.Status.IN_REVIEW},
    }

    def post(self, request, application_id):
        # odlučivati smije samo vlasnik prilike; za tuđu prijavu 404
        application = get_object_or_404(
            Application.objects.select_related("opportunity", "artist"),
            application_id=application_id,
            opportunity__organizer=request.user.organizer_profile,
            opportunity__deleted_at__isnull=True,
        )

        if application.opportunity.status not in self.DECISION_OPPORTUNITY_STATUSES:
            raise ValidationError(
                {"detail": "Decisions can only be made while the opportunity is open, closed or in selection."}
            )
        if application.status not in self.ALLOWED_FROM[self.decision]:
            raise ValidationError(
                {"detail": f"This action is not possible for an application with status '{application.status}'."}
            )

        if self.decision == "accept":
            application.status = Application.Status.ACCEPTED
            application.save(update_fields=["status"])
        elif self.decision == "reject":
            serializer = RejectApplicationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            application.status = Application.Status.REJECTED
            application.rejection_reason = serializer.validated_data["reason"].strip()
            application.save(update_fields=["status", "rejection_reason"])
        else:
            serializer = RequestInfoSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            application.status = Application.Status.NEEDS_INFO
            application.info_request = serializer.validated_data["message"]
            application.save(update_fields=["status", "info_request"])

        return Response(OrganizerApplicationSerializer(application).data)


# F-015: umjetnik šalje dopunu prijave koju je organizator zatražio
class ApplicationMaterialsView(APIView):
    permission_classes = [IsArtist]

    def post(self, request, application_id):
        # dopunu šalje samo umjetnik čija je prijava; za tuđu prijavu 404
        application = get_object_or_404(
            Application.objects.select_related("opportunity"),
            application_id=application_id,
            artist=request.user.artist_profile,
            opportunity__deleted_at__isnull=True,
        )

        if application.status != Application.Status.NEEDS_INFO:
            raise ValidationError({"detail": "The organizer has not requested additional information."})
        # na završenoj prilici organizator više ne odlučuje pa dopuna nema smisla
        if application.opportunity.status not in ApplicationDecisionView.DECISION_OPPORTUNITY_STATUSES:
            raise ValidationError({"detail": "This opportunity is finished."})

        serializer = ApplicationMaterialsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # novi materijali se dodaju postojećima, a prijava ide natrag organizatoru
        with transaction.atomic():
            ApplicationMaterial.objects.bulk_create(
                ApplicationMaterial(application=application, name=m["name"], url=m["url"])
                for m in serializer.validated_data["materials"]
            )
            application.status = Application.Status.IN_REVIEW
            application.save(update_fields=["status"])

        return Response(ApplicationSerializer(application).data)
