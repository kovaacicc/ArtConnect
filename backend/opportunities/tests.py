from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from portfolio.models import ArtField, Artwork, ArtworkFile
from users.models import ArtistProfile, OrganizerProfile, User

from .models import Application, ApplicationMaterial, Opportunity


def make_organizer(email="org@example.com", approved=True):
    user = User.objects.create_user(
        email=email, display_name="Org", role=User.Role.ORGANIZER
    )
    profile = OrganizerProfile.objects.create(
        user=user, name="Galerija X", approved=approved
    )
    return user, profile


class CreateOpportunityTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        self.client.force_login(self.user)
        self.url = reverse("opportunity-list")

    def payload(self, **overrides):
        payload = {
            "type": "exhibition",
            "title": "Proljetna izložba",
            "description": "Skupna izložba slikara.",
            "field": self.field.pk,
            "deadline": (timezone.localdate() + timedelta(days=30)).isoformat(),
        }
        payload.update(overrides)
        return payload

    def post(self, payload):
        return self.client.post(self.url, payload, format="json")

    def test_not_logged_in_returns_401(self):
        response = APIClient().post(self.url, self.payload(), format="json")
        self.assertEqual(response.status_code, 401)

    def test_artist_returns_403(self):
        artist = User.objects.create_user(email="test@example.com", display_name="TestIme")
        self.client.force_login(artist)
        self.assertEqual(self.post(self.payload()).status_code, 403)

    def test_organizer_creates_opportunity_in_preparation(self):
        response = self.post(self.payload())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "preparation")

        opportunity = Opportunity.objects.get(pk=response.data["id"])
        self.assertEqual(opportunity.organizer, self.profile)

    def test_status_in_request_is_ignored(self):
        response = self.post(self.payload(status="open"))
        self.assertEqual(response.data["status"], "preparation")

    def test_missing_title_returns_400(self):
        payload = self.payload()
        del payload["title"]
        response = self.post(payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.data)

    def test_deadline_in_past_returns_400(self):
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.post(self.payload(deadline=past))
        self.assertEqual(response.status_code, 400)
        self.assertIn("deadline", response.data)

    def test_null_deadline_is_accepted_for_draft(self):
        response = self.post(self.payload(deadline=None))
        self.assertEqual(response.status_code, 201)

    def test_starts_at_in_past_returns_400(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        response = self.post(self.payload(starts_at=past))
        self.assertEqual(response.status_code, 400)
        self.assertIn("starts_at", response.data)

    def test_ends_at_in_past_returns_400(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        response = self.post(self.payload(ends_at=past))
        self.assertEqual(response.status_code, 400)
        self.assertIn("ends_at", response.data)

    def test_future_event_time_is_accepted(self):
        start = timezone.now() + timedelta(days=40)
        response = self.post(self.payload(
            starts_at=start.isoformat(),
            ends_at=(start + timedelta(hours=2)).isoformat(),
        ))
        self.assertEqual(response.status_code, 201)


class ListOpportunitiesTests(APITestCase):
    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        _, profile = make_organizer()
        for title, status in [("Draft", "preparation"), ("Open", "open")]:
            Opportunity.objects.create(
                organizer=profile, field=field, type="exhibition",
                title=title, status=status,
            )
        self.url = reverse("opportunity-list")

    def test_not_logged_in_returns_401(self):
        self.assertEqual(APIClient().get(self.url).status_code, 401)

    def test_artist_sees_only_published(self):
        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["title"] for item in response.data], ["Open"])

class MyOpportunitiesTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        _, other_profile = make_organizer("other@example.com")

        for profile, title, status in [
            (self.profile, "My draft", "preparation"),
            (self.profile, "My open", "open"),
            (other_profile, "Their draft", "preparation"),
        ]:
            Opportunity.objects.create(
                organizer=profile, field=self.field, type="exhibition",
                title=title, status=status,
            )
        self.url = reverse("opportunity-mine")

    def test_organizer_sees_own_including_drafts_but_not_others(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            sorted(item["title"] for item in response.data), ["My draft", "My open"]
        )

    def test_artist_returns_403(self):
        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)
        self.assertEqual(self.client.get(self.url).status_code, 403)


class OpportunityDetailTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        self.other_user, _ = make_organizer("other@example.com")
        self.draft = Opportunity.objects.create(
            organizer=self.profile, field=self.field, type="exhibition",
            title="Draft", status="preparation",
        )
        self.open = Opportunity.objects.create(
            organizer=self.profile, field=self.field, type="exhibition",
            title="Open", status="open",
        )
        self.artist = User.objects.create_user(email="a@example.com", display_name="Ana")

    def url(self, opportunity):
        return reverse("opportunity-detail", args=[opportunity.pk])

    def test_not_logged_in_returns_401(self):
        self.assertEqual(APIClient().get(self.url(self.open)).status_code, 401)

    def test_artist_can_open_published(self):
        self.client.force_login(self.artist)
        response = self.client.get(self.url(self.open))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Open")

    def test_artist_cannot_open_draft_returns_404(self):
        self.client.force_login(self.artist)
        self.assertEqual(self.client.get(self.url(self.draft)).status_code, 404)

    def test_owner_can_open_own_draft(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url(self.draft)).status_code, 200)

    def test_other_organizer_cannot_open_draft_returns_404(self):
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(self.url(self.draft)).status_code, 404)


class StatusChangeTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        self.client.force_login(self.user)
        self.opportunity = self.make_opportunity()

    def make_opportunity(self, profile=None, **kwargs):
        defaults = dict(
            organizer=profile or self.profile,
            field=self.field,
            type="exhibition",
            title="Izložba",
            description="Opis",
            deadline=timezone.localdate() + timedelta(days=30),
        )
        defaults.update(kwargs)
        return Opportunity.objects.create(**defaults)

    def change(self, new_status, opportunity=None):
        opportunity = opportunity or self.opportunity
        url = reverse("opportunity-status", args=[opportunity.pk])
        return self.client.post(url, {"status": new_status}, format="json")

    def test_publish_moves_preparation_to_open(self):
        response = self.change("open")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "open")
        self.opportunity.refresh_from_db()
        self.assertEqual(self.opportunity.status, "open")

    def test_first_publish_sets_published_at(self):
        self.assertIsNone(self.opportunity.published_at)
        self.change("open")
        self.opportunity.refresh_from_db()
        self.assertIsNotNone(self.opportunity.published_at)

    def test_reopening_keeps_original_published_at(self):
        self.change("open")
        self.opportunity.refresh_from_db()
        first_published_at = self.opportunity.published_at
        self.change("closed")
        self.change("open")
        self.opportunity.refresh_from_db()
        self.assertEqual(self.opportunity.published_at, first_published_at)

    def test_full_lifecycle(self):
        for new_status in ("open", "closed", "open", "selection", "finished"):
            self.assertEqual(self.change(new_status).status_code, 200, new_status)

    def test_invalid_transition_returns_400(self):
        response = self.change("finished")
        self.assertEqual(response.status_code, 400)
        self.opportunity.refresh_from_db()
        self.assertEqual(self.opportunity.status, "preparation")

    def test_cannot_leave_finished(self):
        self.opportunity.status = "finished"
        self.opportunity.save()
        self.assertEqual(self.change("open").status_code, 400)

    def test_publish_requires_deadline_and_description(self):
        opportunity = self.make_opportunity(deadline=None, description="")
        response = self.change("open", opportunity)
        self.assertEqual(response.status_code, 400)
        self.assertIn("deadline", response.data)
        self.assertIn("description", response.data)

    def test_unapproved_organizer_cannot_publish_returns_403(self):
        user, profile = make_organizer("new@example.com", approved=False)
        self.client.force_login(user)
        opportunity = self.make_opportunity(profile)
        self.assertEqual(self.change("open", opportunity).status_code, 403)

    def test_other_organizer_gets_404(self):
        other_user, _ = make_organizer("other@example.com")
        self.client.force_login(other_user)
        self.assertEqual(self.change("open").status_code, 404)

    def test_artist_gets_403(self):
        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)
        self.assertEqual(self.change("open").status_code, 403)


class UpdateOpportunityTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        self.client.force_login(self.user)

    def make_opportunity(self, **kwargs):
        defaults = dict(
            organizer=self.profile,
            field=self.field,
            type="exhibition",
            title="Izložba",
            description="Opis",
            deadline=timezone.localdate() + timedelta(days=30),
        )
        defaults.update(kwargs)
        return Opportunity.objects.create(**defaults)

    def patch(self, opportunity, payload):
        url = reverse("opportunity-detail", args=[opportunity.pk])
        return self.client.patch(url, payload, format="json")

    def test_draft_can_be_edited_freely(self):
        opportunity = self.make_opportunity()
        response = self.patch(opportunity, {"title": "Novi naziv", "reward": "100 EUR"})
        self.assertEqual(response.status_code, 200)
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.title, "Novi naziv")
        self.assertEqual(opportunity.reward, "100 EUR")

    def test_published_allows_location_deadline_and_time(self):
        opportunity = self.make_opportunity(status="open")
        new_deadline = (timezone.localdate() + timedelta(days=60)).isoformat()
        response = self.patch(opportunity, {
            "address": "Nova adresa 5",
            "latitude": "44.000000",
            "longitude": "16.000000",
            "deadline": new_deadline,
            "starts_at": "2030-05-01T10:00:00Z",
            "ends_at": "2030-05-01T12:00:00Z",
        })
        self.assertEqual(response.status_code, 200)
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.address, "Nova adresa 5")
        self.assertEqual(opportunity.deadline.isoformat(), new_deadline)

    def test_patch_deadline_to_past_returns_400(self):
        opportunity = self.make_opportunity(status="open")
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.patch(opportunity, {"deadline": past})
        self.assertEqual(response.status_code, 400)
        self.assertIn("deadline", response.data)

    def test_patch_unchanged_expired_deadline_is_accepted(self):
        past = timezone.localdate() - timedelta(days=5)
        opportunity = self.make_opportunity(status="open", deadline=past)
        response = self.patch(opportunity, {"deadline": past.isoformat(), "address": "Nova"})
        self.assertEqual(response.status_code, 200)

    def test_published_deadline_cannot_be_removed(self):
        opportunity = self.make_opportunity(status="open")
        response = self.patch(opportunity, {"deadline": None})
        self.assertEqual(response.status_code, 400)
        self.assertIn("deadline", response.data)

    def test_draft_deadline_can_be_removed(self):
        opportunity = self.make_opportunity()
        response = self.patch(opportunity, {"deadline": None})
        self.assertEqual(response.status_code, 200)

    def test_patch_event_time_to_past_returns_400(self):
        opportunity = self.make_opportunity()
        past = (timezone.now() - timedelta(days=1)).isoformat()
        response = self.patch(opportunity, {"starts_at": past})
        self.assertEqual(response.status_code, 400)
        self.assertIn("starts_at", response.data)

    def test_published_rejects_other_fields(self):
        opportunity = self.make_opportunity(status="open")
        response = self.patch(opportunity, {"title": "Hijack", "reward": "1 EUR"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.data)
        self.assertIn("reward", response.data)
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.title, "Izložba")

    def test_published_accepts_unchanged_value_for_locked_field(self):
        opportunity = self.make_opportunity(status="open")
        response = self.patch(opportunity, {"title": "Izložba", "address": "Druga"})
        self.assertEqual(response.status_code, 200)

    def test_finished_cannot_be_edited(self):
        opportunity = self.make_opportunity(status="finished")
        self.assertEqual(self.patch(opportunity, {"address": "X"}).status_code, 400)

    def test_status_cannot_be_changed_through_patch(self):
        opportunity = self.make_opportunity()
        self.patch(opportunity, {"status": "open"})
        opportunity.refresh_from_db()
        self.assertEqual(opportunity.status, "preparation")

    def test_other_organizer_gets_404(self):
        opportunity = self.make_opportunity(status="open")
        other_user, _ = make_organizer("other@example.com")
        self.client.force_login(other_user)
        self.assertEqual(self.patch(opportunity, {"address": "X"}).status_code, 404)

    def test_artist_gets_403(self):
        opportunity = self.make_opportunity(status="open")
        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)
        self.assertEqual(self.patch(opportunity, {"address": "X"}).status_code, 403)

    def test_put_is_not_allowed(self):
        opportunity = self.make_opportunity()
        url = reverse("opportunity-detail", args=[opportunity.pk])
        self.assertEqual(self.client.put(url, {}, format="json").status_code, 405)


class DeleteOpportunityTests(APITestCase):
    def setUp(self):
        self.field = ArtField.objects.create(name="Painting")
        self.user, self.profile = make_organizer()
        self.client.force_login(self.user)

    def make_opportunity(self, **kwargs):
        defaults = dict(
            organizer=self.profile, field=self.field, type="exhibition", title="Izložba"
        )
        defaults.update(kwargs)
        return Opportunity.objects.create(**defaults)

    def delete(self, opportunity, payload=None):
        url = reverse("opportunity-detail", args=[opportunity.pk])
        return self.client.delete(url, payload, format="json")

    def test_published_delete_saves_reason_and_hides_it(self):
        opportunity = self.make_opportunity(status="open")
        response = self.delete(opportunity, {"reason": "Izložba otkazana"})
        self.assertEqual(response.status_code, 204)

        opportunity.refresh_from_db()  # redak i dalje postoji u bazi
        self.assertIsNotNone(opportunity.deleted_at)
        self.assertEqual(opportunity.deletion_reason, "Izložba otkazana")

        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)
        self.assertEqual(self.client.get(reverse("opportunity-list")).data, [])
        url = reverse("opportunity-detail", args=[opportunity.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_deleted_is_hidden_from_owner_list_too(self):
        opportunity = self.make_opportunity(status="open")
        self.delete(opportunity, {"reason": "x"})
        self.assertEqual(self.client.get(reverse("opportunity-mine")).data, [])

    def test_published_delete_without_reason_returns_400(self):
        opportunity = self.make_opportunity(status="open")
        for payload in (None, {}, {"reason": "   "}):
            self.assertEqual(self.delete(opportunity, payload).status_code, 400)
        opportunity.refresh_from_db()
        self.assertIsNone(opportunity.deleted_at)

    def test_draft_is_removed_without_reason(self):
        opportunity = self.make_opportunity()
        self.assertEqual(self.delete(opportunity).status_code, 204)
        self.assertFalse(Opportunity.objects.filter(pk=opportunity.pk).exists())

    def test_deleted_cannot_be_deleted_again(self):
        opportunity = self.make_opportunity(status="open")
        self.delete(opportunity, {"reason": "x"})
        self.assertEqual(self.delete(opportunity, {"reason": "x"}).status_code, 404)

    def test_other_organizer_gets_404(self):
        opportunity = self.make_opportunity(status="open")
        other_user, _ = make_organizer("other@example.com")
        self.client.force_login(other_user)
        self.assertEqual(self.delete(opportunity, {"reason": "x"}).status_code, 404)
        opportunity.refresh_from_db()
        self.assertIsNone(opportunity.deleted_at)

    def test_artist_gets_403(self):
        opportunity = self.make_opportunity(status="open")
        artist = User.objects.create_user(email="a@example.com", display_name="Ana")
        self.client.force_login(artist)
        self.assertEqual(self.delete(opportunity, {"reason": "x"}).status_code, 403)


def make_artist(email="art@example.com"):
    user = User.objects.create_user(email=email, display_name="Art", role=User.Role.ARTIST)
    profile = ArtistProfile.objects.create(user=user, first_name="Ana", last_name="Anić")
    return user, profile


class ApplyToOpportunityTests(APITestCase):
    """F-012: prijava umjetnika na priliku."""

    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        self.organizer_user, organizer = make_organizer()
        self.opportunity = Opportunity.objects.create(
            organizer=organizer,
            field=field,
            type="exhibition",
            title="Salon",
            status=Opportunity.Status.OPEN,
            deadline=timezone.localdate() + timedelta(days=10),
        )

        self.artist_user, self.artist = make_artist()
        self.public_artwork = Artwork.objects.create(artist=self.artist, title="Javno")
        self.private_artwork = Artwork.objects.create(
            artist=self.artist, title="Privatno", is_public=False
        )

        _, other_artist = make_artist(email="other@example.com")
        self.other_artwork = Artwork.objects.create(artist=other_artist, title="Tuđe")

        self.client.force_login(self.artist_user)
        self.url = reverse("opportunity-apply", args=[self.opportunity.pk])

    def payload(self, **overrides):
        payload = {
            "message": "Pozdrav",
            "artwork_ids": [self.public_artwork.pk],
            "materials": [{"name": "CV", "url": "https://example.com/cv.pdf"}],
        }
        payload.update(overrides)
        return payload

    def apply(self, payload):
        return self.client.post(self.url, payload, format="json")

    def test_artist_can_apply(self):
        response = self.apply(self.payload())
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], "submitted")

        application = self.opportunity.applications.get()
        self.assertEqual(list(application.artworks.all()), [self.public_artwork])
        self.assertEqual(application.materials.get().name, "CV")

    def test_cannot_apply_twice(self):
        self.apply(self.payload())
        response = self.apply(self.payload())
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.opportunity.applications.count(), 1)

    def test_private_artwork_rejected(self):
        response = self.apply(self.payload(artwork_ids=[self.private_artwork.pk]))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.opportunity.applications.count(), 0)

    def test_other_artists_artwork_rejected(self):
        response = self.apply(self.payload(artwork_ids=[self.other_artwork.pk]))
        self.assertEqual(response.status_code, 400)

    def test_needs_at_least_one_artwork(self):
        response = self.apply(self.payload(artwork_ids=[]))
        self.assertEqual(response.status_code, 400)

    def test_closed_opportunity_rejected(self):
        self.opportunity.status = Opportunity.Status.CLOSED
        self.opportunity.save()
        self.assertEqual(self.apply(self.payload()).status_code, 400)

    def test_passed_deadline_rejected(self):
        self.opportunity.deadline = timezone.localdate() - timedelta(days=1)
        self.opportunity.save()
        self.assertEqual(self.apply(self.payload()).status_code, 400)

    def test_opportunity_in_preparation_not_found(self):
        self.opportunity.status = Opportunity.Status.PREPARATION
        self.opportunity.save()
        self.assertEqual(self.apply(self.payload()).status_code, 404)

    def test_organizer_cannot_apply(self):
        self.client.force_login(self.organizer_user)
        self.assertEqual(self.apply(self.payload()).status_code, 403)

    def test_anonymous_cannot_apply(self):
        self.client.logout()
        self.assertEqual(self.apply(self.payload()).status_code, 401)


class MyApplicationsTests(APITestCase):
    """F-013: umjetnik vidi svoje prijave i njihov status."""

    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        self.organizer_user, organizer = make_organizer()
        opportunity = Opportunity.objects.create(
            organizer=organizer,
            field=field,
            type="exhibition",
            title="Salon",
            status=Opportunity.Status.OPEN,
        )
        self.artist_user, artist = make_artist()
        artwork = Artwork.objects.create(artist=artist, title="Javno")

        self.application = Application.objects.create(
            opportunity=opportunity,
            artist=artist,
            status=Application.Status.REJECTED,
            rejection_reason="Ne odgovara temi",
        )
        self.application.artworks.add(artwork)

        self.url = reverse("application-mine")

    def test_artist_sees_own_application(self):
        self.client.force_login(self.artist_user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        application = response.data[0]
        self.assertEqual(application["opportunity_title"], "Salon")
        self.assertEqual(application["status"], "rejected")
        self.assertEqual(application["rejection_reason"], "Ne odgovara temi")
        self.assertEqual(application["artworks"][0]["title"], "Javno")

    def test_artist_does_not_see_other_artists_applications(self):
        other_user, _ = make_artist(email="other@example.com")
        self.client.force_login(other_user)
        response = self.client.get(self.url)
        self.assertEqual(response.data, [])

    def test_organizer_forbidden(self):
        self.client.force_login(self.organizer_user)
        self.assertEqual(self.client.get(self.url).status_code, 403)


# F-014: organizator pregledava prijave na svoju priliku
class OrganizerApplicationListTests(APITestCase):

    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        self.organizer_user, organizer = make_organizer()
        self.opportunity = Opportunity.objects.create(
            organizer=organizer,
            field=field,
            type="exhibition",
            title="Salon",
            status=Opportunity.Status.OPEN,
        )
        self.artist_user, self.artist = make_artist()
        self.artwork = Artwork.objects.create(
            artist=self.artist, title="Pejzaž", year_created=2024, technique="ulje na platnu"
        )
        ArtworkFile.objects.create(
            artwork=self.artwork, url="https://example.com/pejzaz.jpg", file_type="image"
        )

        self.application = Application.objects.create(
            opportunity=self.opportunity, artist=self.artist, message="Pozdrav"
        )
        self.application.artworks.add(self.artwork)
        ApplicationMaterial.objects.create(
            application=self.application, name="Životopis", url="https://example.com/cv.pdf"
        )

        self.client.force_login(self.organizer_user)
        self.url = reverse("opportunity-apply", args=[self.opportunity.pk])

    def test_owner_sees_applications_in_expected_shape(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        application = response.data[0]
        self.assertEqual(application["id"], self.application.pk)
        self.assertEqual(application["status"], "submitted")
        self.assertEqual(application["message"], "Pozdrav")
        self.assertEqual(application["info_request"], "")
        self.assertEqual(application["artist"], {"id": self.artist_user.pk, "name": "Ana Anić"})

        artwork = application["artworks"][0]
        self.assertEqual(artwork["title"], "Pejzaž")
        self.assertEqual(artwork["year_created"], 2024)
        self.assertEqual(artwork["technique"], "ulje na platnu")
        self.assertEqual(artwork["files"][0]["url"], "https://example.com/pejzaz.jpg")

        material = application["materials"][0]
        self.assertEqual(material["name"], "Životopis")
        self.assertIn("id", material)

    def test_no_applications_returns_empty_list(self):
        self.application.delete()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_other_organizer_gets_404(self):
        other_user, _ = make_organizer("other@example.com")
        self.client.force_login(other_user)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_deleted_opportunity_returns_404(self):
        self.opportunity.deleted_at = timezone.now()
        self.opportunity.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_removed_artwork_is_not_shown(self):
        self.artwork.deleted_at = timezone.now()
        self.artwork.save()
        response = self.client.get(self.url)
        self.assertEqual(response.data[0]["artworks"], [])

    def test_artist_gets_403(self):
        self.client.force_login(self.artist_user)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_anonymous_gets_401(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 401)


# F-014, F-015: organizator prihvaća, odbija ili traži dopunu prijave
class ApplicationDecisionTests(APITestCase):

    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        self.organizer_user, organizer = make_organizer()
        self.opportunity = Opportunity.objects.create(
            organizer=organizer,
            field=field,
            type="exhibition",
            title="Salon",
            status=Opportunity.Status.OPEN,
        )
        self.artist_user, artist = make_artist()
        self.application = Application.objects.create(opportunity=self.opportunity, artist=artist)
        self.client.force_login(self.organizer_user)

    def decide(self, decision, data=None):
        url = reverse(f"application-{decision}", args=[self.application.pk])
        return self.client.post(url, data, format="json")

    def current_status(self):
        self.application.refresh_from_db()
        return self.application.status

    def test_accept(self):
        response = self.decide("accept")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "accepted")
        self.assertEqual(response.data["artist"]["name"], "Ana Anić")
        self.assertEqual(self.current_status(), "accepted")

    def test_reject_with_reason_is_visible_to_artist(self):
        response = self.decide("reject", {"reason": "Ne odgovara temi"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "rejected")
        self.assertEqual(response.data["rejection_reason"], "Ne odgovara temi")

        self.client.force_login(self.artist_user)
        mine = self.client.get(reverse("application-mine")).data[0]
        self.assertEqual(mine["status"], "rejected")
        self.assertEqual(mine["rejection_reason"], "Ne odgovara temi")

    def test_reject_without_reason(self):
        response = self.decide("reject")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["rejection_reason"], "")
        self.assertEqual(self.current_status(), "rejected")

    def test_request_info(self):
        response = self.decide("request-info", {"message": "Pošaljite životopis."})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "needs_info")
        self.assertEqual(response.data["info_request"], "Pošaljite životopis.")
        self.assertEqual(self.current_status(), "needs_info")

    def test_request_info_requires_message(self):
        for data in (None, {}, {"message": "   "}):
            self.assertEqual(self.decide("request-info", data).status_code, 400, data)
        self.assertEqual(self.current_status(), "submitted")

    def test_decision_is_final(self):
        self.decide("accept")
        self.assertEqual(self.decide("reject").status_code, 400)
        self.assertEqual(self.decide("request-info", {"message": "X"}).status_code, 400)
        self.assertEqual(self.current_status(), "accepted")

    def test_rejected_cannot_be_accepted(self):
        self.decide("reject")
        self.assertEqual(self.decide("accept").status_code, 400)
        self.assertEqual(self.current_status(), "rejected")

    def test_while_waiting_for_info_can_decide_but_not_request_again(self):
        self.decide("request-info", {"message": "Pošaljite životopis."})
        self.assertEqual(self.decide("request-info", {"message": "Još nešto"}).status_code, 400)
        self.assertEqual(self.decide("accept").status_code, 200)

    def test_decisions_allowed_while_open_closed_or_in_selection(self):
        for opportunity_status in ("closed", "selection"):
            self.opportunity.status = opportunity_status
            self.opportunity.save()
            self.application.status = Application.Status.SUBMITTED
            self.application.save()
            self.assertEqual(self.decide("accept").status_code, 200, opportunity_status)

    def test_no_decisions_when_opportunity_finished(self):
        self.opportunity.status = Opportunity.Status.FINISHED
        self.opportunity.save()
        self.assertEqual(self.decide("accept").status_code, 400)
        self.assertEqual(self.current_status(), "submitted")

    def test_other_organizer_gets_404(self):
        other_user, _ = make_organizer("other@example.com")
        self.client.force_login(other_user)
        self.assertEqual(self.decide("accept").status_code, 404)
        self.assertEqual(self.current_status(), "submitted")

    def test_artist_gets_403(self):
        self.client.force_login(self.artist_user)
        self.assertEqual(self.decide("accept").status_code, 403)

    def test_anonymous_gets_401(self):
        self.client.logout()
        self.assertEqual(self.decide("accept").status_code, 401)


# F-015: umjetnik vidi zahtjev za dopunu i šalje dodatne materijale
class ApplicationMaterialsTests(APITestCase):
    def setUp(self):
        field = ArtField.objects.create(name="Painting")
        self.organizer_user, organizer = make_organizer()
        self.opportunity = Opportunity.objects.create(
            organizer=organizer,
            field=field,
            type="exhibition",
            title="Salon",
            status=Opportunity.Status.OPEN,
        )
        self.artist_user, artist = make_artist()
        self.application = Application.objects.create(
            opportunity=self.opportunity,
            artist=artist,
            status=Application.Status.NEEDS_INFO,
            info_request="Pošaljite životopis.",
        )
        ApplicationMaterial.objects.create(
            application=self.application, name="Portfolio", url="https://example.com/portfolio"
        )
        self.client.force_login(self.artist_user)

    def send(self, data):
        url = reverse("application-materials", args=[self.application.pk])
        return self.client.post(url, data, format="json")

    def current_status(self):
        self.application.refresh_from_db()
        return self.application.status

    def test_artist_sees_info_request(self):
        mine = self.client.get(reverse("application-mine")).data[0]
        self.assertEqual(mine["status"], "needs_info")
        self.assertEqual(mine["info_request"], "Pošaljite životopis.")

    def test_send_materials_moves_to_in_review(self):
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "in_review")
        self.assertEqual(self.current_status(), "in_review")

    def test_materials_are_added_to_existing(self):
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertCountEqual(
            [m["name"] for m in response.data["materials"]], ["Portfolio", "Životopis"]
        )

    def test_organizer_sees_supplement_and_can_decide(self):
        self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})

        self.client.force_login(self.organizer_user)
        url = reverse("opportunity-apply", args=[self.opportunity.pk])
        listed = self.client.get(url).data[0]
        self.assertEqual(listed["status"], "in_review")
        self.assertIn("Životopis", [m["name"] for m in listed["materials"]])

        accept = reverse("application-accept", args=[self.application.pk])
        self.assertEqual(self.client.post(accept).status_code, 200)

    def test_invalid_url_returns_400(self):
        response = self.send({"materials": [{"name": "Životopis", "url": "nije-poveznica"}]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("materials", response.data)
        self.assertEqual(self.current_status(), "needs_info")
        self.assertEqual(self.application.materials.count(), 1)

    def test_materials_are_required(self):
        for data in (None, {}, {"materials": []}, {"materials": [{"name": "", "url": "https://example.com/cv"}]}):
            self.assertEqual(self.send(data).status_code, 400, data)
        self.assertEqual(self.current_status(), "needs_info")

    def test_only_when_info_was_requested(self):
        for application_status in ("submitted", "in_review", "accepted", "rejected"):
            self.application.status = application_status
            self.application.save()
            response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
            self.assertEqual(response.status_code, 400, application_status)
            self.assertEqual(self.current_status(), application_status)

    def test_not_on_finished_opportunity(self):
        self.opportunity.status = Opportunity.Status.FINISHED
        self.opportunity.save()
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.current_status(), "needs_info")

    def test_other_artist_gets_404(self):
        other_user, _ = make_artist("other@example.com")
        self.client.force_login(other_user)
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.current_status(), "needs_info")

    def test_organizer_gets_403(self):
        self.client.force_login(self.organizer_user)
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_gets_401(self):
        self.client.logout()
        response = self.send({"materials": [{"name": "Životopis", "url": "https://example.com/cv"}]})
        self.assertEqual(response.status_code, 401)
