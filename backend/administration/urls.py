from django.urls import path

from .views import (
    AdminArtFieldDetailView,
    AdminArtFieldListCreateView,
    AdminArtworkDetailView,
    AdminArtworkListView,
    AdminOpportunityDetailView,
    AdminOpportunityListView,
    AdminOrganizerApprovalView,
    AdminUserActiveView,
    AdminUserDetailView,
    AdminUserListView,
    MonthlyReportView,
    SearchCriterionDetailView,
    SearchCriterionListCreateView,
    SystemSettingDetailView,
    SystemSettingListCreateView,
)

urlpatterns = [
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("users/<int:user_id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path(
        "users/<int:user_id>/block/",
        AdminUserActiveView.as_view(is_active=False),
        name="admin-user-block",
    ),
    path(
        "users/<int:user_id>/unblock/",
        AdminUserActiveView.as_view(is_active=True),
        name="admin-user-unblock",
    ),
    path(
        "users/<int:user_id>/approve/",
        AdminOrganizerApprovalView.as_view(approved=True),
        name="admin-organizer-approve",
    ),
    path(
        "users/<int:user_id>/revoke-approval/",
        AdminOrganizerApprovalView.as_view(approved=False),
        name="admin-organizer-revoke",
    ),
    path("opportunities/", AdminOpportunityListView.as_view(), name="admin-opportunity-list"),
    path(
        "opportunities/<int:opportunity_id>/",
        AdminOpportunityDetailView.as_view(),
        name="admin-opportunity-detail",
    ),
    path("artworks/", AdminArtworkListView.as_view(), name="admin-artwork-list"),
    path(
        "artworks/<int:artwork_id>/",
        AdminArtworkDetailView.as_view(),
        name="admin-artwork-detail",
    ),
    path("art-fields/", AdminArtFieldListCreateView.as_view(), name="admin-art-field-list"),
    path(
        "art-fields/<int:field_id>/",
        AdminArtFieldDetailView.as_view(),
        name="admin-art-field-detail",
    ),
    path(
        "search-criteria/",
        SearchCriterionListCreateView.as_view(),
        name="admin-search-criterion-list",
    ),
    path(
        "search-criteria/<int:criterion_id>/",
        SearchCriterionDetailView.as_view(),
        name="admin-search-criterion-detail",
    ),
    path("settings/", SystemSettingListCreateView.as_view(), name="admin-setting-list"),
    path(
        "settings/<str:setting_key>/",
        SystemSettingDetailView.as_view(),
        name="admin-setting-detail",
    ),
    path("reports/monthly/", MonthlyReportView.as_view(), name="admin-monthly-report"),
]
