from django.urls import path

from .views import (
    AdminArtworkDetailView,
    AdminArtworkListView,
    AdminOpportunityDetailView,
    AdminOpportunityListView,
    AdminOrganizerApprovalView,
    AdminUserActiveView,
    AdminUserDetailView,
    AdminUserListView,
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
]
