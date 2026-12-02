from tempfile import TemporaryDirectory

from allauth.account.models import EmailAddress

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from core.models import (
    BookListing,
    BookSwap,
    Community,
    CommunityMembership,
    CommunityMembershipRequest,
    Genre,
)


class ResetDatabaseCommandTests(TransactionTestCase):
    def setUp(self):
        super().setUp()
        self.temp_media = TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.media_override.enable()

    def tearDown(self):
        self.media_override.disable()
        self.temp_media.cleanup()
        super().tearDown()

    def test_reset_database_seeds_local_data(self):
        call_command("reset_database")

        self.assertTrue(
            EmailAddress.objects.filter(
                user__username="admin",
                email="admin@test.com",
                verified=True,
                primary=True,
            ).exists()
        )
        self.assertEqual(Community.objects.count(), 3)
        self.assertEqual(BookListing.objects.count(), 6)
        self.assertEqual(
            BookListing.objects.filter(status=BookListing.Status.PENDING).count(), 1
        )
        self.assertTrue(
            BookSwap.objects.filter(status=BookSwap.Status.ACCEPTED).exists()
        )
        self.assertTrue(
            BookSwap.objects.filter(status=BookSwap.Status.PROPOSED).exists()
        )
        self.assertTrue(
            CommunityMembershipRequest.objects.filter(
                status=CommunityMembershipRequest.Status.PENDING
            ).exists()
        )
        self.assertTrue(Genre.objects.filter(name="Sci-Fi").exists())


class BookSwapTests(TransactionTestCase):
    def test_swap_can_be_proposed_and_accepted_without_offered_books(self):
        proposer = User.objects.create_user(username="proposer")
        receiver = User.objects.create_user(username="receiver")
        community = Community.objects.create(
            name="Swap Circle",
            created_by=proposer,
        )
        CommunityMembership.objects.create(user=proposer, community=community)
        CommunityMembership.objects.create(user=receiver, community=community)
        requested_listing = BookListing.objects.create(
            title="Requested book",
            authors="Author",
            cover="cover.jpg",
            owner=receiver,
            status=BookListing.Status.AVAILABLE,
        )
        requested_listing.communities.add(community)

        client = Client()
        client.force_login(proposer)
        url = (
            reverse("new_swap", args=[community.id])
            + f"?proposed_to={receiver.id}"
            + f"&requested_book_listing_ids={requested_listing.id}"
        )
        self.assertContains(
            client.get(url),
            "You don't have any books available to offer in this community. "
            "You can still propose the swap without offering a book.",
            count=1,
        )
        response = client.post(
            url,
            {
                "form-TOTAL_FORMS": 2,
                "form-INITIAL_FORMS": 2,
                "form-MIN_NUM_FORMS": 0,
                "form-MAX_NUM_FORMS": 1000,
                "form-0-book_listings": [requested_listing.id],
            },
        )

        swap = BookSwap.objects.get()
        self.assertRedirects(response, reverse("swap", args=[swap.id]))
        self.assertFalse(swap.offered_listings.exists())
        swap.accept(receiver)
        self.assertEqual(swap.status, BookSwap.Status.ACCEPTED)
        self.assertContains(
            client.get(reverse("swaps")),
            '<span class="font-style:italic">nothing</span>',
            html=True,
        )
        swap_response = client.get(reverse("swap", args=[swap.id]))
        self.assertContains(
            swap_response,
            '<li class="font-style:italic">nothing</li>',
            html=True,
        )
        self.assertContains(
            swap_response,
            '<img class="swap-books__cover" src="/media/cover.jpg" '
            'alt="Cover of Requested book">',
            html=True,
        )
        self.assertContains(
            swap_response,
            '<figcaption class="swap-books__title">Requested book</figcaption>',
            html=True,
        )


class ListingCommunitiesTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user(username="owner")
        self.community = Community.objects.create(name="Joined", created_by=owner)
        CommunityMembership.objects.create(user=owner, community=self.community)
        self.listing = BookListing.objects.create(
            title="Shared book",
            authors="Author",
            cover="cover.jpg",
            owner=owner,
            status=BookListing.Status.AVAILABLE,
        )
        self.url = reverse("listing", args=[self.listing.id])
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(owner)
        self.client.get(self.url)
        self.csrf = {"csrfmiddlewaretoken": self.client.cookies["csrftoken"].value}

    def test_autosave_can_select_and_clear_communities(self):
        response = self.client.post(
            self.url,
            {**self.csrf, "communities": [self.community.id]},
            HTTP_HX_REQUEST="true",
        )
        self.assertContains(response, "Last saved at")
        self.assertNotContains(response, "<form")
        self.assertEqual(list(self.listing.communities.all()), [self.community])

        response = self.client.post(self.url, self.csrf, HTTP_HX_REQUEST="true")
        self.assertContains(response, "Last saved at")
        self.assertFalse(self.listing.communities.exists())

    def test_invalid_autosave_preserves_existing_selection(self):
        self.listing.communities.add(self.community)
        other = Community.objects.create(
            name="Not joined", created_by=self.listing.owner
        )
        response = self.client.post(
            self.url, {**self.csrf, "communities": [other.id]}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, "Could not save")
        self.assertContains(response, "Select a valid choice")
        self.assertEqual(list(self.listing.communities.all()), [self.community])

    def test_manual_update_redirects_and_saves(self):
        response = self.client.post(
            self.url, {**self.csrf, "communities": [self.community.id]}
        )
        self.assertRedirects(response, self.url)
        self.assertEqual(list(self.listing.communities.all()), [self.community])

    def test_autosave_requires_csrf_token(self):
        response = self.client.post(
            self.url, {"communities": [self.community.id]}, HTTP_HX_REQUEST="true"
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.listing.communities.exists())


class CommunityMembershipTests(TransactionTestCase):
    def test_member_can_leave_community(self):
        user = User.objects.create_user(
            username="reader",
            email="reader@test.com",
            password="password",
        )
        community = Community.objects.create(
            name="Swap Circle",
            description="A local book swap group.",
            created_by=user,
        )
        CommunityMembership.objects.create(user=user, community=community)

        client = Client()
        self.assertTrue(client.login(username="reader", password="password"))

        response = client.post(reverse("leave_community", args=[community.id]))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("community", args=[community.id]))
        self.assertFalse(
            CommunityMembership.objects.filter(user=user, community=community).exists()
        )
