from datetime import datetime, timedelta, timezone as dt_timezone

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from opportunities.models import Application, Opportunity
from portfolio.models import ArtField, Artwork
from users.models import ArtistProfile, OrganizerProfile, User


def make_admin(email="admin@example.com"):
    return User.objects.create_user(
        email=email, display_name="Admin", role=User.Role.ADMIN
    )


def make_artist(email="artist@example.com", first_name="Ana"):
    user = User.objects.create_user(
        email=email, display_name="Ana", role=User.Role.ARTIST
    )
    ArtistProfile.objects.create(user=user, first_name=first_name, last_name="Horvat")
    return user


def make_organizer(email="org@example.com", name="Galerija X", approved=True):
    user = User.objects.create_user(
        email=email, display_name="Org", role=User.Role.ORGANIZER
    )
    OrganizerProfile.objects.create(user=user, name=name, approved=approved)
    return user


def make_opportunity(organizer, **kwargs):
    field, _ = ArtField.objects.get_or_create(name="Painting")
    defaults = dict(
        organizer=organizer.organizer_profile,
        field=field,
        type="exhibition",
        title="Izložba",
        description="Opis",
        deadline=timezone.localdate() + timedelta(days=30),
        status="open",
    )
    defaults.update(kwargs)
    return Opportunity.objects.create(**defaults)


class AdminAccessTests(APITestCase):
    def setUp(self):
        self.url = reverse("admin-user-list")

    def test_anonymous_gets_401(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_artist_gets_403(self):
        self.client.force_login(make_artist())
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_organizer_gets_403(self):
        self.client.force_login(make_organizer())
        self.assertEqual(self.client.get(self.url).status_code, 403)


class AdminUserListTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.artist = make_artist()
        self.organizer = make_organizer()
        self.url = reverse("admin-user-list")

    def emails(self, response):
        return {user["email"] for user in response.data}

    def test_lists_artists_and_organizers_without_admins(self):
        make_admin("other-admin@example.com")
        User.objects.create_superuser(email="super@example.com", display_name="Dev")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.emails(response), {"artist@example.com", "org@example.com"})

    def test_filter_by_role(self):
        response = self.client.get(self.url, {"role": "organizer"})
        self.assertEqual(self.emails(response), {"org@example.com"})

    def test_filter_by_is_active(self):
        self.artist.is_active = False
        self.artist.save()
        response = self.client.get(self.url, {"is_active": "false"})
        self.assertEqual(self.emails(response), {"artist@example.com"})

    def test_search_by_profile_name(self):
        response = self.client.get(self.url, {"search": "galerija"})
        self.assertEqual(self.emails(response), {"org@example.com"})

    def test_response_contains_status_and_profile(self):
        response = self.client.get(self.url, {"role": "artist"})
        user = response.data[0]
        self.assertTrue(user["is_active"])
        self.assertIn("registered_at", user)
        self.assertEqual(user["artist_profile"]["first_name"], "Ana")


class AdminUserDetailTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.artist = make_artist()
        self.organizer = make_organizer()

    def url(self, user):
        return reverse("admin-user-detail", args=[user.pk])

    def test_get_user_detail(self):
        response = self.client.get(self.url(self.artist))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "artist@example.com")

    def test_admin_is_not_visible_returns_404(self):
        other_admin = make_admin("other-admin@example.com")
        self.assertEqual(self.client.get(self.url(other_admin)).status_code, 404)
        self.assertEqual(self.client.get(self.url(self.admin)).status_code, 404)

    def test_patch_artist_profile(self):
        response = self.client.patch(
            self.url(self.artist),
            {"display_name": "Ana H.", "artist_profile": {"biography": "Nova biografija"}},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["display_name"], "Ana H.")
        self.assertEqual(response.data["artist_profile"]["biography"], "Nova biografija")
        self.artist.artist_profile.refresh_from_db()
        self.assertEqual(self.artist.artist_profile.first_name, "Ana")

    def test_patch_organizer_profile(self):
        response = self.client.patch(
            self.url(self.organizer),
            {"organizer_profile": {"description": "Novi opis"}},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["organizer_profile"]["description"], "Novi opis")

    def test_patch_wrong_profile_returns_400(self):
        response = self.client.patch(
            self.url(self.artist),
            {"organizer_profile": {"name": "X"}},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_patch_cannot_change_email_role_or_approval(self):
        self.client.patch(
            self.url(self.organizer),
            {
                "email": "new@example.com",
                "role": "admin",
                "is_active": False,
                "organizer_profile": {"approved": False},
            },
            format="json",
        )
        self.organizer.refresh_from_db()
        self.assertEqual(self.organizer.email, "org@example.com")
        self.assertEqual(self.organizer.role, "organizer")
        self.assertTrue(self.organizer.is_active)
        self.assertTrue(self.organizer.organizer_profile.approved)

    def test_delete_artist(self):
        response = self.client.delete(self.url(self.artist))
        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.artist.pk).exists())
        self.assertFalse(ArtistProfile.objects.filter(pk=self.artist.pk).exists())

    def test_delete_organizer_deletes_opportunities(self):
        make_opportunity(self.organizer)
        response = self.client.delete(self.url(self.organizer))
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Opportunity.objects.exists())

    def test_cannot_delete_admin(self):
        other_admin = make_admin("other-admin@example.com")
        self.assertEqual(self.client.delete(self.url(other_admin)).status_code, 404)
        self.assertTrue(User.objects.filter(pk=other_admin.pk).exists())

    def test_artist_cannot_delete_users(self):
        self.client.force_login(make_artist("other@example.com"))
        self.assertEqual(self.client.delete(self.url(self.artist)).status_code, 403)


class AdminUserBlockTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.artist = make_artist()
        self.organizer = make_organizer()

    def block(self, user):
        return self.client.post(reverse("admin-user-block", args=[user.pk]))

    def unblock(self, user):
        return self.client.post(reverse("admin-user-unblock", args=[user.pk]))

    def test_block_and_unblock(self):
        response = self.block(self.artist)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_active"])
        self.artist.refresh_from_db()
        self.assertFalse(self.artist.is_active)

        response = self.unblock(self.artist)
        self.assertEqual(response.status_code, 200)
        self.artist.refresh_from_db()
        self.assertTrue(self.artist.is_active)

    def test_blocked_user_gets_401(self):
        self.block(self.artist)
        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(reverse("me")).status_code, 401)

    def test_cannot_block_admin(self):
        other_admin = make_admin("other-admin@example.com")
        self.assertEqual(self.block(other_admin).status_code, 404)
        self.assertEqual(self.block(self.admin).status_code, 404)
        other_admin.refresh_from_db()
        self.assertTrue(other_admin.is_active)

    def test_blocked_organizer_opportunities_are_hidden(self):
        opportunity = make_opportunity(self.organizer)
        detail_url = reverse("opportunity-detail", args=[opportunity.pk])
        self.block(self.organizer)

        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(reverse("opportunity-list")).data, [])
        self.assertEqual(self.client.get(detail_url).status_code, 404)

        self.client.force_login(self.admin)
        self.unblock(self.organizer)
        self.client.force_login(self.artist)
        self.assertEqual(len(self.client.get(reverse("opportunity-list")).data), 1)
        self.assertEqual(self.client.get(detail_url).status_code, 200)


class AdminOrganizerApprovalTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.pending = make_organizer("pending@example.com", approved=False)
        self.approved = make_organizer("approved@example.com", approved=True)

    def approve(self, user):
        return self.client.post(reverse("admin-organizer-approve", args=[user.pk]))

    def revoke(self, user):
        return self.client.post(reverse("admin-organizer-revoke", args=[user.pk]))

    def publish_as(self, organizer):
        opportunity = make_opportunity(organizer, status="preparation")
        self.client.force_login(organizer)
        url = reverse("opportunity-status", args=[opportunity.pk])
        return self.client.post(url, {"status": "open"}, format="json")

    def test_list_pending_organizers(self):
        make_artist()
        response = self.client.get(reverse("admin-user-list"), {"approved": "false"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([user["email"] for user in response.data], ["pending@example.com"])

    def test_approve_organizer(self):
        response = self.approve(self.pending)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["organizer_profile"]["approved"])
        self.pending.organizer_profile.refresh_from_db()
        self.assertTrue(self.pending.organizer_profile.approved)

    def test_approved_organizer_can_publish(self):
        self.approve(self.pending)
        self.assertEqual(self.publish_as(self.pending).status_code, 200)

    def test_revoke_approval(self):
        response = self.revoke(self.approved)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["organizer_profile"]["approved"])
        self.assertEqual(self.publish_as(self.approved).status_code, 403)

    def test_revoked_organizer_opportunities_are_hidden(self):
        opportunity = make_opportunity(self.approved)
        detail_url = reverse("opportunity-detail", args=[opportunity.pk])
        self.revoke(self.approved)

        self.client.force_login(make_artist())
        self.assertEqual(self.client.get(reverse("opportunity-list")).data, [])
        self.assertEqual(self.client.get(detail_url).status_code, 404)

        self.client.force_login(self.approved)
        self.assertEqual(self.client.get(detail_url).status_code, 200)

        self.client.force_login(self.admin)
        self.approve(self.approved)
        self.assertEqual(len(self.client.get(reverse("opportunity-list")).data), 1)

    def test_approve_artist_returns_400(self):
        artist = make_artist()
        self.assertEqual(self.approve(artist).status_code, 400)

    def test_approve_admin_returns_404(self):
        other_admin = make_admin("other-admin@example.com")
        self.assertEqual(self.approve(other_admin).status_code, 404)

    def test_organizer_cannot_approve_itself(self):
        self.client.force_login(self.pending)
        self.assertEqual(self.approve(self.pending).status_code, 403)
        self.pending.organizer_profile.refresh_from_db()
        self.assertFalse(self.pending.organizer_profile.approved)


class AdminOpportunityTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.organizer = make_organizer()
        self.opportunity = make_opportunity(self.organizer, title="Izložba A")

    def url(self, opportunity):
        return reverse("admin-opportunity-detail", args=[opportunity.pk])

    def remove(self, opportunity, data=None):
        return self.client.delete(self.url(opportunity), data, format="json")

    def titles(self, response):
        return {opportunity["title"] for opportunity in response.data}

    def test_list_contains_all_published_but_not_drafts(self):
        pending = make_organizer("pending@example.com", approved=False)
        make_opportunity(pending, title="Neodobreni")
        blocked = make_organizer("blocked@example.com")
        make_opportunity(blocked, title="Blokirani")
        blocked.is_active = False
        blocked.save()
        make_opportunity(self.organizer, title="Nacrt", status="preparation")

        response = self.client.get(reverse("admin-opportunity-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titles(response), {"Izložba A", "Neodobreni", "Blokirani"})

    def test_filter_by_status_and_search(self):
        make_opportunity(self.organizer, title="Radionica B", status="closed")
        url = reverse("admin-opportunity-list")
        self.assertEqual(self.titles(self.client.get(url, {"status": "closed"})), {"Radionica B"})
        self.assertEqual(self.titles(self.client.get(url, {"search": "izložba"})), {"Izložba A"})

    def test_remove_with_reason(self):
        response = self.remove(self.opportunity, {"reason": "Neprimjeren sadržaj"})
        self.assertEqual(response.status_code, 204)
        self.opportunity.refresh_from_db()
        self.assertIsNotNone(self.opportunity.deleted_at)
        self.assertEqual(self.opportunity.deletion_reason, "Neprimjeren sadržaj")

        self.client.force_login(make_artist())
        self.assertEqual(self.client.get(reverse("opportunity-list")).data, [])

    def test_remove_requires_reason(self):
        for data in (None, {}, {"reason": "   "}):
            self.assertEqual(self.remove(self.opportunity, data).status_code, 400, data)
        self.opportunity.refresh_from_db()
        self.assertIsNone(self.opportunity.deleted_at)

    def test_removed_are_listed_with_deleted_filter(self):
        self.remove(self.opportunity, {"reason": "Neprimjeren sadržaj"})
        url = reverse("admin-opportunity-list")
        self.assertEqual(self.client.get(url).data, [])
        response = self.client.get(url, {"deleted": "true"})
        self.assertEqual(response.data[0]["deletion_reason"], "Neprimjeren sadržaj")

    def test_cannot_remove_twice(self):
        self.remove(self.opportunity, {"reason": "Prvi put"})
        self.assertEqual(self.remove(self.opportunity, {"reason": "Drugi put"}).status_code, 400)
        self.opportunity.refresh_from_db()
        self.assertEqual(self.opportunity.deletion_reason, "Prvi put")

    def test_draft_is_not_available(self):
        draft = make_opportunity(self.organizer, status="preparation")
        self.assertEqual(self.client.get(self.url(draft)).status_code, 404)

    def test_admin_cannot_edit_opportunity(self):
        response = self.client.patch(self.url(self.opportunity), {"title": "Novo"}, format="json")
        self.assertEqual(response.status_code, 405)

    def test_organizer_gets_403(self):
        self.client.force_login(self.organizer)
        self.assertEqual(self.client.get(reverse("admin-opportunity-list")).status_code, 403)
        self.assertEqual(self.remove(self.opportunity, {"reason": "X"}).status_code, 403)


class AdminArtworkTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.artist = make_artist()
        self.artist.artist_profile.portfolio_public = True
        self.artist.artist_profile.save()
        self.artwork = Artwork.objects.create(artist=self.artist.artist_profile, title="Pejzaž")

    def url(self, artwork):
        return reverse("admin-artwork-detail", args=[artwork.pk])

    def remove(self, artwork, data=None):
        return self.client.delete(self.url(artwork), data, format="json")

    def titles(self, response):
        return {artwork["title"] for artwork in response.data}

    def test_list_contains_private_artworks_of_all_artists(self):
        other = make_artist("other@example.com", first_name="Iva")
        Artwork.objects.create(artist=other.artist_profile, title="Privatno", is_public=False)
        response = self.client.get(reverse("admin-artwork-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.titles(response), {"Pejzaž", "Privatno"})

    def test_filter_by_artist(self):
        other = make_artist("other@example.com", first_name="Iva")
        Artwork.objects.create(artist=other.artist_profile, title="Portret")
        response = self.client.get(reverse("admin-artwork-list"), {"artist": other.pk})
        self.assertEqual(self.titles(response), {"Portret"})
        self.assertEqual(response.data[0]["artist_id"], other.pk)

    def test_remove_with_reason_hides_artwork(self):
        response = self.remove(self.artwork, {"reason": "Kršenje autorskih prava"})
        self.assertEqual(response.status_code, 204)
        self.artwork.refresh_from_db()
        self.assertIsNotNone(self.artwork.deleted_at)
        self.assertEqual(self.artwork.deletion_reason, "Kršenje autorskih prava")

        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(reverse("artwork-list")).data, [])
        detail_url = reverse("artwork-detail", args=[self.artwork.pk])
        self.assertEqual(self.client.get(detail_url).status_code, 404)

        self.client.force_login(make_artist("viewer@example.com"))
        public_url = reverse("artist-public", args=[self.artist.pk])
        self.assertEqual(self.client.get(public_url).data["artworks"], [])

    def test_remove_requires_reason(self):
        for data in (None, {}, {"reason": "   "}):
            self.assertEqual(self.remove(self.artwork, data).status_code, 400, data)
        self.artwork.refresh_from_db()
        self.assertIsNone(self.artwork.deleted_at)

    def test_removed_are_listed_with_deleted_filter(self):
        self.remove(self.artwork, {"reason": "Kršenje autorskih prava"})
        url = reverse("admin-artwork-list")
        self.assertEqual(self.client.get(url).data, [])
        response = self.client.get(url, {"deleted": "true"})
        self.assertEqual(response.data[0]["deletion_reason"], "Kršenje autorskih prava")

    def test_admin_cannot_edit_artwork(self):
        response = self.client.patch(self.url(self.artwork), {"title": "Novo"}, format="json")
        self.assertEqual(response.status_code, 405)

    def test_artist_gets_403(self):
        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(reverse("admin-artwork-list")).status_code, 403)
        self.assertEqual(self.remove(self.artwork, {"reason": "X"}).status_code, 403)


class AdminArtFieldTests(APITestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.list_url = reverse("admin-art-field-list")
        self.field = ArtField.objects.create(name="Keramika")

    def detail_url(self, field):
        return reverse("admin-art-field-detail", args=[field.pk])

    def public_names(self):
        return {field["name"] for field in self.client.get(reverse("art-fields")).data}

    def test_create_art_field(self):
        response = self.client.post(self.list_url, {"name": "Strip"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["active"])
        self.assertIn("Strip", self.public_names())

    def test_duplicate_name_returns_400(self):
        response = self.client.post(self.list_url, {"name": "Keramika"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_rename_art_field(self):
        response = self.client.patch(self.detail_url(self.field), {"name": "Keramika i staklo"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.field.refresh_from_db()
        self.assertEqual(self.field.name, "Keramika i staklo")

    def test_deactivated_field_is_hidden_but_listed_for_admin(self):
        response = self.client.patch(self.detail_url(self.field), {"active": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Keramika", self.public_names())
        admin_fields = {field["name"]: field["active"] for field in self.client.get(self.list_url).data}
        self.assertFalse(admin_fields["Keramika"])

    def test_art_field_cannot_be_deleted(self):
        self.assertEqual(self.client.delete(self.detail_url(self.field)).status_code, 405)
        self.assertTrue(ArtField.objects.filter(pk=self.field.pk).exists())

    def test_artist_cannot_create_art_field(self):
        self.client.force_login(make_artist())
        response = self.client.post(self.list_url, {"name": "Strip"}, format="json")
        self.assertEqual(response.status_code, 403)


class SearchCriterionTests(APITestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.list_url = reverse("admin-search-criterion-list")

    def test_create_update_and_delete(self):
        response = self.client.post(self.list_url, {"name": "Lokacija"}, format="json")
        self.assertEqual(response.status_code, 201)
        detail_url = reverse("admin-search-criterion-detail", args=[response.data["id"]])

        response = self.client.patch(detail_url, {"name": "Grad", "active": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"id": response.data["id"], "name": "Grad", "active": False})

        self.assertEqual(len(self.client.get(self.list_url).data), 1)
        self.assertEqual(self.client.delete(detail_url).status_code, 204)
        self.assertEqual(self.client.get(self.list_url).data, [])

    def test_empty_name_returns_400(self):
        response = self.client.post(self.list_url, {"name": ""}, format="json")
        self.assertEqual(response.status_code, 400)


class SystemSettingTests(APITestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.list_url = reverse("admin-setting-list")

    def detail_url(self, key):
        return reverse("admin-setting-detail", args=[key])

    def test_create_update_and_delete(self):
        response = self.client.post(
            self.list_url, {"setting_key": "max_files", "value": "10"}, format="json"
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.patch(
            self.detail_url("max_files"),
            {"setting_key": "renamed", "value": "20"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"setting_key": "max_files", "value": "20"})

        self.assertEqual(self.client.delete(self.detail_url("max_files")).status_code, 204)
        self.assertEqual(self.client.get(self.detail_url("max_files")).status_code, 404)

    def test_duplicate_key_returns_400(self):
        self.client.post(self.list_url, {"setting_key": "max_files", "value": "10"}, format="json")
        response = self.client.post(
            self.list_url, {"setting_key": "max_files", "value": "5"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_organizer_gets_403(self):
        self.client.force_login(make_organizer())
        self.assertEqual(self.client.get(self.list_url).status_code, 403)


def moment(year, month, day=15):
    return datetime(year, month, day, 12, 0, tzinfo=dt_timezone.utc)


class MonthlyReportTests(APITestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.url = reverse("admin-monthly-report")

    def register_artist(self, email, when):
        artist = make_artist(email)
        User.objects.filter(pk=artist.pk).update(registered_at=when)
        return artist

    def test_counts_for_selected_month(self):
        november, december = moment(2026, 11), moment(2026, 12)

        artist = self.register_artist("a1@example.com", november)
        self.register_artist("a2@example.com", december)
        unfinished = User.objects.create_user(email="new@example.com", display_name="Novi")
        organizer = make_organizer()
        User.objects.filter(pk__in=[unfinished.pk, organizer.pk]).update(registered_at=november)

        first = make_opportunity(organizer, title="A", published_at=november)
        make_opportunity(
            organizer, title="B", published_at=november,
            deleted_at=december, deletion_reason="Otkazano",
        )
        second = make_opportunity(organizer, title="C", published_at=december)
        make_opportunity(organizer, title="Nacrt", status="preparation")

        other = make_artist("a3@example.com")
        for application in (
            Application.objects.create(opportunity=first, artist=artist.artist_profile),
            Application.objects.create(opportunity=first, artist=other.artist_profile),
        ):
            Application.objects.filter(pk=application.pk).update(submitted_at=november)
        later = Application.objects.create(opportunity=second, artist=artist.artist_profile)
        Application.objects.filter(pk=later.pk).update(submitted_at=december)

        response = self.client.get(self.url, {"year": 2026, "month": 11})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                "year": 2026,
                "month": 11,
                "registered_artists": 1,
                "published_opportunities": 2,
                "submitted_applications": 2,
            },
        )

    def test_empty_month_returns_zeros(self):
        response = self.client.get(self.url, {"year": 2020, "month": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["registered_artists"], 0)
        self.assertEqual(response.data["published_opportunities"], 0)
        self.assertEqual(response.data["submitted_applications"], 0)

    def test_defaults_to_current_month(self):
        today = timezone.localdate()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data["year"], response.data["month"]), (today.year, today.month))

    def test_invalid_month_returns_400(self):
        for params in ({"year": 2026, "month": 13}, {"year": 2026, "month": "abc"}):
            self.assertEqual(self.client.get(self.url, params).status_code, 400, params)

    def test_organizer_gets_403(self):
        self.client.force_login(make_organizer())
        self.assertEqual(self.client.get(self.url).status_code, 403)
