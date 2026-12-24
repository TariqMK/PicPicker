"""Which date a photo or video gets: embedded capture date first, then the earlier file date."""
from datetime import datetime
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import piexif
from PIL import Image

from picpicker import media  # noqa: F401 - registers HEIC decoding, as the app does
from picpicker.metadata import MetadataMixin, file_date

TAKEN = datetime(2024, 11, 25, 19, 17, 10)
MODIFIED = datetime(2020, 6, 17, 0, 38, 37)


class PhotoDateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def photo(self, name, taken=TAKEN):
        path = self.root / name
        options = {}
        if taken:
            stamp = taken if isinstance(taken, bytes) else taken.strftime('%Y:%m:%d %H:%M:%S').encode()
            options['exif'] = piexif.dump({'Exif': {piexif.ExifIFD.DateTimeOriginal: stamp}})
        Image.new('RGB', (64, 64)).save(path, **options)
        os.utime(path, (MODIFIED.timestamp(), MODIFIED.timestamp()))
        return path

    def test_date_taken_is_read_from_common_formats(self):
        for extension in ('jpg', 'tiff', 'webp', 'png'):
            with self.subTest(extension):
                path = self.photo(f'photo.{extension}')
                self.assertEqual(MetadataMixin().extract_image_date(path), TAKEN)

    @unittest.skipUnless('.heic' in Image.registered_extensions(), 'pillow-heif is not installed')
    def test_date_taken_is_read_from_heic(self):
        self.assertEqual(MetadataMixin().extract_image_date(self.photo('photo.heic')), TAKEN)

    def test_missing_or_blank_date_taken_uses_the_file_date(self):
        for name, taken in (('none.jpg', None), ('none.png', None), ('blank.jpg', b'0000:00:00 00:00:00')):
            with self.subTest(name):
                self.assertEqual(MetadataMixin().extract_image_date(self.photo(name, taken)), MODIFIED)

    def test_unreadable_photo_uses_the_file_date(self):
        path = self.root / 'broken.heic'
        path.write_bytes(b'not a photo')
        os.utime(path, (MODIFIED.timestamp(), MODIFIED.timestamp()))
        self.assertEqual(MetadataMixin().extract_image_date(path), MODIFIED)


class FileDateTests(unittest.TestCase):
    def date(self, **times):
        return file_date(Mock(stat=lambda: SimpleNamespace(**times)))

    def test_earlier_of_created_and_modified(self):
        early, late = TAKEN.timestamp(), datetime(2026, 6, 17).timestamp()
        self.assertEqual(self.date(st_mtime=late, st_birthtime=early), TAKEN)  # edited later
        self.assertEqual(self.date(st_mtime=early, st_birthtime=late), TAKEN)  # copied later

    def test_missing_created_date_uses_modified(self):
        # Linux gives no creation date, and its st_ctime means something else.
        taken, earlier = TAKEN.timestamp(), MODIFIED.timestamp()
        with patch('picpicker.metadata.sys.platform', 'linux'):
            self.assertEqual(self.date(st_mtime=taken, st_ctime=earlier), TAKEN)
        # Some drives report an empty one.
        self.assertEqual(self.date(st_mtime=taken, st_birthtime=0), TAKEN)

    def test_windows_created_date_before_python_3_12(self):
        with patch('picpicker.metadata.sys.platform', 'win32'):
            late = datetime(2026, 6, 17).timestamp()
            self.assertEqual(self.date(st_mtime=late, st_ctime=TAKEN.timestamp()), TAKEN)


if __name__ == '__main__':
    unittest.main()
