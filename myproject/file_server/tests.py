from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import _storage_path
from .models import AccessGrant, File, Folder, PublicLink
from .sync import sync_disk

TEST_ROOT = "C:\\LifeOS-Files-test"


class FileServerTestCase(TestCase):
    def setUp(self):
        from django.conf import settings

        self.addCleanup(self._restore_root)
        self.old_root = settings.FILE_SERVER_ROOT
        settings.FILE_SERVER_ROOT = type(settings.FILE_SERVER_ROOT)(TEST_ROOT)

        self.admin = self._create_user("admin", is_superuser=True)
        self.alice = self._create_user("alice")
        self.bob = self._create_user("bob")

        self.root_folder = Folder.objects.create(name="Семья", owner=self.admin)
        self.public_folder = Folder.objects.create(
            name="Общее", parent=self.root_folder, owner=self.admin
        )
        self.private_folder = Folder.objects.create(
            name="Личное", parent=self.root_folder, owner=self.admin
        )
        AccessGrant.objects.create(
            folder=self.public_folder, user=self.alice, level=AccessGrant.READ
        )

        self.file = File.objects.create(
            folder=self.public_folder,
            name="фото.jpg",
            storage_name="a1" + "b" * 30,
            size=4,
            content_type="image/jpeg",
            uploaded_by=self.alice,
        )
        path = _storage_path(self.file.storage_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"data")

    @staticmethod
    def _create_user(username, is_superuser=False):
        from django.contrib.auth.models import User

        return User.objects.create_user(
            username=username,
            password="pass",
            is_superuser=is_superuser,
            is_staff=is_superuser,
        )

    def tearDown(self):
        import shutil

        from django.conf import settings

        if settings.FILE_SERVER_ROOT.exists():
            shutil.rmtree(str(settings.FILE_SERVER_ROOT))
        settings.FILE_SERVER_ROOT = self.old_root

    def _restore_root(self):
        from django.conf import settings

        settings.FILE_SERVER_ROOT = self.old_root


class AccessTests(FileServerTestCase):
    def test_unauth_redirects_to_login(self):
        response = self.client.get(reverse("file_server:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.headers["Location"])

    def test_authorized_sees_index(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("file_server:index"))
        self.assertEqual(response.status_code, 200)

    def test_user_without_grant_cannot_open_folder(self):
        self.client.force_login(self.bob)
        response = self.client.get(
            reverse("file_server:folder_detail", args=[self.private_folder.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_user_with_read_grant_opens_shared_folder(self):
        self.client.force_login(self.alice)
        response = self.client.get(
            reverse("file_server:folder_detail", args=[self.public_folder.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "фото.jpg")

    def test_read_grant_inherited_from_parent(self):
        AccessGrant.objects.create(
            folder=self.root_folder, user=self.bob, level=AccessGrant.READ
        )
        self.client.force_login(self.bob)
        response = self.client.get(
            reverse("file_server:folder_detail", args=[self.public_folder.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_sees_everything(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("file_server:folder_detail", args=[self.private_folder.pk])
        )
        self.assertEqual(response.status_code, 200)


class FolderTests(FileServerTestCase):
    def test_create_folder_in_writable(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("file_server:folder_create"),
            {"name": "Фильмы", "parent": self.root_folder.pk},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Folder.objects.filter(name="Фильмы", parent=self.root_folder).exists()
        )

    def test_readonly_user_cannot_create_folder(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse("file_server:folder_create"),
            {"name": "Недозволенная", "parent": self.public_folder.pk},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Folder.objects.filter(name="Недозволенная").exists())

    def test_rename_folder(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("file_server:folder_rename", args=[self.public_folder.pk]),
            {"name": "Новое имя"},
        )
        self.assertEqual(response.status_code, 302)
        self.public_folder.refresh_from_db()
        self.assertEqual(self.public_folder.name, "Новое имя")


class FileTests(FileServerTestCase):
    def test_upload_file(self):
        self.client.force_login(self.admin)
        content = b"hello file"
        uploaded = SimpleUploadedFile("док.txt", content, content_type="text/plain")
        response = self.client.post(
            reverse("file_server:file_upload", args=[self.public_folder.pk]),
            {"file": uploaded},
        )
        self.assertEqual(response.status_code, 302)
        file_obj = File.objects.get(name="док.txt")
        self.assertEqual(_storage_path(file_obj.storage_name).read_bytes(), content)

    def test_download_file(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("file_server:file_download", args=[self.file.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"data")

    def test_download_forbidden_without_access(self):
        self.client.force_login(self.bob)
        response = self.client.get(
            reverse("file_server:file_download", args=[self.file.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_stream_supports_range(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("file_server:file_stream", args=[self.file.pk]),
            HTTP_RANGE="bytes=0-1",
        )
        self.assertEqual(response.status_code, 206)
        self.assertEqual(response.content, b"da")
        self.assertEqual(response["Content-Range"], "bytes 0-1/4")

    def test_stream_invalid_range(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("file_server:file_stream", args=[self.file.pk]),
            HTTP_RANGE="bytes=10-20",
        )
        self.assertEqual(response.status_code, 416)

    def test_delete_moves_to_trash(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("file_server:file_delete", args=[self.file.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.file.refresh_from_db()
        self.assertTrue(self.file.is_deleted)

    def test_restore_from_trash(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("file_server:file_delete", args=[self.file.pk]))
        response = self.client.post(
            reverse("file_server:file_restore", args=[self.file.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.file.refresh_from_db()
        self.assertFalse(self.file.is_deleted)

    def test_purge_removes_file_from_disk(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("file_server:file_delete", args=[self.file.pk]))
        path = _storage_path(self.file.storage_name)
        self.client.post(reverse("file_server:file_purge", args=[self.file.pk]))
        self.assertFalse(File.objects.filter(pk=self.file.pk).exists())
        self.assertFalse(path.exists())

    def test_upload_to_root(self):
        self.client.force_login(self.admin)
        uploaded = SimpleUploadedFile("корень.txt", b"root", content_type="text/plain")
        response = self.client.post(
            reverse("file_server:file_upload_root"), {"file": uploaded}
        )
        self.assertEqual(response.status_code, 302)
        file_obj = File.objects.get(name="корень.txt")
        self.assertIsNone(file_obj.folder)
        self.assertEqual(_storage_path(file_obj.storage_name).read_bytes(), b"root")

    def test_upload_to_root_forbidden_for_regular_user(self):
        self.client.force_login(self.bob)
        uploaded = SimpleUploadedFile("x.txt", b"x", content_type="text/plain")
        response = self.client.post(
            reverse("file_server:file_upload_root"), {"file": uploaded}
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(File.objects.filter(name="x.txt").exists())

    def test_index_shows_root_files_to_admin(self):
        root_file = File.objects.create(
            folder=None,
            name="в_корне.txt",
            storage_name="ff" + "c" * 30,
            size=1,
            uploaded_by=self.admin,
        )
        path = _storage_path(root_file.storage_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"r")
        self.client.force_login(self.admin)
        response = self.client.get(reverse("file_server:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "в_корне.txt")

    def test_index_does_not_show_others_root_files(self):
        root_file = File.objects.create(
            folder=None,
            name="секрет.txt",
            storage_name="ee" + "d" * 30,
            size=1,
            uploaded_by=self.admin,
        )
        path = _storage_path(root_file.storage_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"r")
        self.client.force_login(self.bob)
        response = self.client.get(reverse("file_server:index"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "секрет.txt")


class PublicLinkTests(FileServerTestCase):
    def test_public_link_downloads_without_login(self):
        self.client.logout()
        link = PublicLink.objects.create(file=self.file, created_by=self.admin)
        response = self.client.get(
            reverse("file_server:public_link", args=[link.token])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"data")

    def test_expired_link_is_404(self):
        self.client.logout()
        link = PublicLink.objects.create(
            file=self.file,
            created_by=self.admin,
            expires_at=timezone.now() - timedelta(days=1),
        )
        response = self.client.get(
            reverse("file_server:public_link", args=[link.token])
        )
        self.assertEqual(response.status_code, 404)


class SyncTests(FileServerTestCase):
    def test_sync_imports_file_from_root(self):
        from django.conf import settings

        root = settings.FILE_SERVER_ROOT
        root.mkdir(parents=True, exist_ok=True)
        dropped = root / "фильм.mp4"
        dropped.write_bytes(b"abc")

        imported = sync_disk(owner=self.admin)

        self.assertEqual(imported, ["фильм.mp4"])
        file_obj = File.objects.get(name="фильм.mp4")
        self.assertFalse(dropped.exists())
        self.assertEqual(_storage_path(file_obj.storage_name).read_bytes(), b"abc")

    def test_sync_skips_known_files(self):
        from django.conf import settings

        root = settings.FILE_SERVER_ROOT
        root.mkdir(parents=True, exist_ok=True)
        (root / "новый.txt").write_bytes(b"x")
        sync_disk(owner=self.admin)
        imported = sync_disk(owner=self.admin)
        self.assertEqual(imported, [])

    def test_sync_creates_folder_structure(self):
        from django.conf import settings

        root = settings.FILE_SERVER_ROOT
        sub = root / "Документы" / "Счета"
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "счёт.pdf").write_bytes(b"%PDF")

        sync_disk(owner=self.admin)

        file_obj = File.objects.get(name="счёт.pdf")
        self.assertEqual(file_obj.folder.name, "Счета")
        self.assertEqual(file_obj.folder.parent.name, "Документы")

    def test_owner_has_implicit_write_access(self):
        self.client.force_login(self.alice)
        owned = Folder.objects.create(name="Моё", owner=self.alice)
        response = self.client.post(
            reverse("file_server:folder_create"),
            {"name": "Вложенная", "parent": owned.pk},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Folder.objects.filter(name="Вложенная", parent=owned).exists()
        )

    def test_owner_sees_own_folder_in_index(self):
        self.client.force_login(self.bob)
        Folder.objects.create(name="Бобик", owner=self.bob)
        response = self.client.get(reverse("file_server:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Бобик")


class SearchTests(FileServerTestCase):
    def test_search_finds_visible_files(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("file_server:search"), {"q": "фото"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "фото.jpg")

    def test_search_hides_inaccessible_files(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("file_server:search"), {"q": "фото"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "фото.jpg")
