import os
import tempfile
import time
import uuid
from pathlib import Path

from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from FileHub.models import Main_Storage, Raw_Storage
from FileHub.temporary_uploads import (
    SESSION_AGE,
    SESSION_COOKIE_NAME,
    SESSION_COOKIE_SALT,
)


@override_settings(DATABASE_SECTION_READY=False)
class TemporaryUploadTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.temp_dir.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.temp_dir.cleanup)

    def test_upload_is_available_in_its_session_without_database_records(self):
        uploaded_file = SimpleUploadedFile(
            "sample.pdf",
            b"temporary demo content",
            content_type="application/pdf",
        )

        response = self.client.post(
            reverse("file_upload"),
            {"document": uploaded_file},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "sample.pdf")
        self.assertContains(response, "Temporary upload")
        self.assertEqual(Raw_Storage.objects.count(), 0)
        self.assertEqual(Main_Storage.objects.count(), 0)

        session_id = signing.loads(
            self.client.cookies[SESSION_COOKIE_NAME].value,
            salt=SESSION_COOKIE_SALT,
            max_age=SESSION_AGE,
        )
        session_dir = Path(self.temp_dir.name) / "temporary_uploads" / session_id
        stored_path = next(session_dir.iterdir())
        self.assertEqual(stored_path.read_bytes(), b"temporary demo content")

        file_id = stored_path.name[:32]
        file_response = self.client.get(
            reverse("temporary_file", args=[file_id])
        )
        self.assertEqual(file_response.status_code, 200)
        self.assertEqual(
            b"".join(file_response.streaming_content),
            b"temporary demo content",
        )
        self.assertEqual(
            Client().get(reverse("temporary_file", args=[file_id])).status_code,
            404,
        )

        revisit_response = self.client.get(reverse("show_data"))
        self.assertContains(revisit_response, "sample.pdf")

    def test_upload_without_a_file_shows_validation_message(self):
        response = self.client.post(reverse("file_upload"), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a file before uploading.")

    def test_expired_session_files_are_cleaned_on_a_later_request(self):
        response = self.client.post(
            reverse("file_upload"),
            {
                "document": SimpleUploadedFile(
                    "sample.pdf",
                    b"temporary demo content",
                    content_type="application/pdf",
                )
            },
        )
        self.assertEqual(response.status_code, 302)

        session_id = signing.loads(
            self.client.cookies[SESSION_COOKIE_NAME].value,
            salt=SESSION_COOKIE_SALT,
            max_age=SESSION_AGE,
        )
        session_dir = Path(self.temp_dir.name) / "temporary_uploads" / session_id
        expired_at = time.time() - SESSION_AGE - 1
        os.utime(session_dir, (expired_at, expired_at))

        Client().get(reverse("file_upload"))

        self.assertFalse(session_dir.exists())
