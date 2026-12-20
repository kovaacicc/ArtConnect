from django.urls import path
from .views import (
    CsrfView,
    LogoutView,
    MeView,
    PublicOrganizerListView,
    PublicOrganizerView,
    RegisterView,
)

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    path("organizers/", PublicOrganizerListView.as_view(), name="organizer-list"),
    path(
        "organizers/<int:organizer_id>/",
        PublicOrganizerView.as_view(),
        name="organizer-public",
    ),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/csrf/", CsrfView.as_view(), name="csrf"),
]