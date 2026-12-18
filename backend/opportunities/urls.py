from django.urls import path

from .views import (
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
]
