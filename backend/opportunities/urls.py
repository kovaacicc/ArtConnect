from django.urls import path

from .views import (
    ApplicationDecisionView,
    ApplicationMaterialsView,
    MyApplicationListView,
    MyOpportunityListView,
    OpportunityApplyView,
    OpportunityDetailView,
    OpportunityListCreateView,
    OpportunityStatusView,
)

urlpatterns = [
    path("", OpportunityListCreateView.as_view(), name="opportunity-list"),
    path("mine/", MyOpportunityListView.as_view(), name="opportunity-mine"),
    path("applications/mine/", MyApplicationListView.as_view(), name="application-mine"),
    path("<int:opportunity_id>/", OpportunityDetailView.as_view(), name="opportunity-detail"),
    path("<int:opportunity_id>/status/", OpportunityStatusView.as_view(), name="opportunity-status"),
    path("<int:opportunity_id>/applications/", OpportunityApplyView.as_view(), name="opportunity-apply"),
    path(
        "applications/<int:application_id>/accept/",
        ApplicationDecisionView.as_view(decision="accept"),
        name="application-accept",
    ),
    path(
        "applications/<int:application_id>/reject/",
        ApplicationDecisionView.as_view(decision="reject"),
        name="application-reject",
    ),
    path(
        "applications/<int:application_id>/request-info/",
        ApplicationDecisionView.as_view(decision="request_info"),
        name="application-request-info",
    ),
    path(
        "applications/<int:application_id>/materials/",
        ApplicationMaterialsView.as_view(),
        name="application-materials",
    ),
]
