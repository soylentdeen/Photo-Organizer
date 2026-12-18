"""Finds out when a video was recorded, using only the standard library."""
import os, re, struct
from datetime import datetime, timedelta, timezone

# MP4/QuickTime family: the recording date is stored inside the file.
QUICKTIME_EXTENSIONS = (".mp4", ".mov", ".m4v", ".3gp", ".3g2")
# Other containers: only a date in the file name is used.
OTHER_EXTENSIONS = (".avi", ".mkv", ".webm", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg")
VIDEO_EXTENSIONS = QUICKTIME_EXTENSIONS + OTHER_EXTENSIONS

# QuickTime timestamps count seconds from this date, in UTC.
QUICKTIME_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)
# Cameras without a set clock write 0, or a date close to one of the epochs.
EARLIEST_YEAR = 1990
# Metadata is small. A larger size means the file is damaged.
MAX_METADATA_SIZE = 64 * 1024 * 1024

# Covers long recordings and videos recorded in another time zone.
MAX_NAME_DIFFERENCE = timedelta(days=1)

APPLE_DATE_KEY = b"com.apple.quicktime.creationdate"
FILENAME_DATE = re.compile(
    r"(?<!\d)(\d{4})[-_.]?(\d{2})[-_.]?(\d{2})[-_. T]+(\d{2})[-_.]?(\d{2})[-_.]?(\d{2})(\d{3})?(?!\d)")


def is_video(path):
    return path.lower().endswith(VIDEO_EXTENSIONS)


def get_video_date(path):
    """Returns the local recording time as a datetime, or None if it is unknown."""
    nameDate = _get_filename_date(path)
    if not path.lower().endswith(QUICKTIME_EXTENSIONS):
        return nameDate

    metaDate, isLocal = _get_quicktime_date(path)
    if metaDate is None:
        return nameDate
    # The date in mvhd is UTC, and some phones store the end of the recording.
    # Phones name videos after the local start time, so use the name if it is
    # close enough to be the same recording.
    if not isLocal and nameDate and abs(nameDate - metaDate) <= MAX_NAME_DIFFERENCE:
        return nameDate
    return metaDate


def _get_quicktime_date(path):
    """Returns (date, whether the file itself stores it as local time)."""
    try:
        with open(path, "rb") as file:
            for kind, start, end in _boxes(file, 0, os.path.getsize(path)):
                if kind == b"moov":
                    # Apple's own tag holds the local time where the video was
                    # recorded, so it is better than the UTC time in mvhd.
                    date = _get_apple_date(file, start, end)
                    if date:
                        return date, True
                    return _get_mvhd_date(file, start, end), False
    except (OSError, struct.error, ValueError, OverflowError):
        pass
    return None, False


def _boxes(file, start, end):
    """Yields (type, content start, content end) for each box in the given range."""
    while start + 8 <= end:
        file.seek(start)
        size, kind = struct.unpack(">I4s", file.read(8))
        header = 8
        if size == 1:
            size = struct.unpack(">Q", file.read(8))[0]
            header = 16
        elif size == 0:
            size = end - start
        if size < header or start + size > end:
            return
        yield kind, start + header, start + size
        start += size


def _read(file, start, end):
    if end - start > MAX_METADATA_SIZE:
        raise ValueError("Metadata is too large")
    file.seek(start)
    return file.read(end - start)


def _get_mvhd_date(file, start, end):
    for kind, boxStart, boxEnd in _boxes(file, start, end):
        if kind == b"mvhd":
            data = _read(file, boxStart, boxEnd)
            # Version 1 uses 64-bit timestamps.
            seconds = struct.unpack_from(">Q" if data[:1] == b"\x01" else ">I", data, 4)[0]
            date = QUICKTIME_EPOCH + timedelta(seconds=seconds)
            if date.year < EARLIEST_YEAR:
                return None
            # Photos use local time, so convert to the time zone of this computer.
            return date.astimezone().replace(tzinfo=None)
    return None


def _get_apple_date(file, start, end):
    for kind, metaStart, metaEnd in _boxes(file, start, end):
        if kind != b"meta":
            continue
        boxes = {k: (s, e) for k, s, e in _boxes(file, metaStart, metaEnd)}
        if b"keys" not in boxes or b"ilst" not in boxes:
            continue

        # 'keys' lists the key names. 'ilst' refers to them by number, from 1.
        keys = _read(file, *boxes[b"keys"])
        position, number, wanted = 8, 0, None
        while position + 8 <= len(keys):
            size = struct.unpack_from(">I", keys, position)[0]
            if size < 8:
                break
            number += 1
            if keys[position + 8:position + size] == APPLE_DATE_KEY:
                wanted = struct.pack(">I", number)
            position += size

        for item, itemStart, itemEnd in _boxes(file, *boxes[b"ilst"]):
            if item != wanted:
                continue
            for name, dataStart, dataEnd in _boxes(file, itemStart, itemEnd):
                if name == b"data":
                    # 8 bytes of type and locale, then e.g. 2023-01-13T21:18:23+0100
                    text = _read(file, dataStart + 8, dataEnd).decode("utf-8", "replace")
                    return _make_date(re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)", text))
    return None


def _get_filename_date(path):
    return _make_date(FILENAME_DATE.search(os.path.splitext(os.path.basename(path))[0]))


def _make_date(match):
    if match is None:
        return None
    parts = [int(part) for part in match.groups() if part is not None]
    if len(parts) == 7:
        parts[6] *= 1000
    try:
        date = datetime(*parts)
    except ValueError:
        return None
    return date if date.year >= EARLIEST_YEAR else None
