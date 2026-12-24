"""Metadata operations for the desktop application."""

from datetime import datetime
import sys
from .processes import run_background
import piexif
from PIL import Image


def file_date(path):
    """Return the earlier of a file's created and modified dates.

    Copying a file usually resets its created date and editing it resets its
    modified date, so the earlier one is closer to when it was taken.
    """
    stat = path.stat()
    created = getattr(stat, 'st_birthtime', None)
    if created is None and sys.platform == 'win32':
        created = stat.st_ctime  # The creation date on Windows before Python 3.12.
    # Linux gives no creation date, and some drives report an empty one.
    if created and created > 0:
        return datetime.fromtimestamp(min(created, stat.st_mtime))
    return datetime.fromtimestamp(stat.st_mtime)


def parse_exif_date(value):
    if isinstance(value, bytes):
        value = value.decode()
    return datetime.strptime(value.strip('\0 '), '%Y:%m:%d %H:%M:%S')


class MetadataMixin:
    def get_video_date(self, video_path):
        if not self.ffmpeg_available:
            return file_date(video_path)
        
        try:
            result = run_background(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json', 
                 '-show_entries', 'format_tags=creation_time', str(video_path)],
                capture_output=True, text=True, timeout=5
            )
            
            import json
            data = json.loads(result.stdout)
            
            if 'format' in data and 'tags' in data['format']:
                creation_time = data['format']['tags'].get('creation_time')
                if creation_time:
                    dt = datetime.fromisoformat(creation_time.replace('Z', '+00:00'))
                    return dt.replace(tzinfo=None)
        except:
            pass
        
        return file_date(video_path)


    def extract_image_date(self, img_path):
        try:
            exif_data = piexif.load(str(img_path))
            if piexif.ExifIFD.DateTimeOriginal in exif_data['Exif']:
                return parse_exif_date(exif_data['Exif'][piexif.ExifIFD.DateTimeOriginal])
        except:
            pass

        # piexif can't read HEIC or PNG files; Pillow can.
        try:
            with Image.open(img_path) as img:
                # PNG's own getexif() decodes the whole picture when it finds no EXIF, which
                # is slow in a scan, so read only what opening the file has already loaded.
                exif = Image.Image.getexif(img)
                taken = exif.get_ifd(0x8769).get(piexif.ExifIFD.DateTimeOriginal)
            if taken:
                return parse_exif_date(taken)
        except:
            pass
        
        try:
            return file_date(img_path)
        except:
            return None


    def matches_this_day(self, file_date, reference_date=None):
        if file_date is None:
            return False
        if reference_date is None:
            reference_date = self.viewing_date  # Use the currently selected viewing date
        return file_date.month == reference_date.month and file_date.day == reference_date.day


    def matches_specific_date(self, file_date, target_date):
        if file_date is None or target_date is None:
            return False
        if file_date.tzinfo is not None:
            file_date = file_date.replace(tzinfo=None)
        file_date_only = datetime(file_date.year, file_date.month, file_date.day)
        target_date_only = datetime(target_date.year, target_date.month, target_date.day)
        return file_date_only == target_date_only


    def format_file_size(self, size_bytes):
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


