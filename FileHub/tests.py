from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from FileHub.models import Main_Storage, Raw_Storage


@override_settings(DATABASE_SECTION_READY=False)
class DemoUploadTests(TestCase):
    def test_upload_is_acknowledged_but_not_saved(self):
        uploaded_file = SimpleUploadedFile(
            "sample.txt",
            b"temporary demo content",
            content_type="text/plain",
        )

        response = self.client.post(
            reverse("file_upload"),
            {"document": uploaded_file},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "sample.txt")
        self.assertContains(response, "does not save the file")
        self.assertEqual(Raw_Storage.objects.count(), 0)
        self.assertEqual(Main_Storage.objects.count(), 0)

        revisit_response = self.client.get(reverse("file_upload"))
        self.assertNotContains(revisit_response, "sample.txt")

    def test_upload_without_a_file_shows_validation_message(self):
        response = self.client.post(reverse("file_upload"), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a file before uploading.")
