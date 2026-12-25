"""Classes: the days a course runs on, what its card says, and batches of one class."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

from app.components.activity import classes
from app.components.activity import interface as activity


def test_Given_mon_wed_fri_for_two_weeks_Then_six_class_days() -> None:
    days = classes.class_dates(date(2027, 1, 4), [0, 2, 4], 2)  # 4 Jan 2027 is a Monday
    assert [d.day for d in days] == [4, 6, 8, 11, 13, 15]


def test_Given_a_start_mid_week_Then_only_days_from_then_on() -> None:
    assert [d.day for d in classes.class_dates(date(2027, 1, 6), [0, 2], 1)] == [6, 11]


def test_Given_class_rows_Then_card_summary_is_in_india_time() -> None:
    rows = [(classes.at(date(2027, 1, d), time(18, 0)), classes.at(date(2027, 1, d), time(19, 0))) for d in (6, 4)]
    s = classes.summarise(rows, datetime(2027, 1, 5, tzinfo=UTC))
    assert s is not None
    assert (s["weekdays"], s["from"], s["to"], s["classes"]) == ([0, 2], "18:00", "19:00", 2)
    assert s["next_at"].startswith("2027-01-06")
    assert classes.summarise(rows[:1], datetime(2027, 1, 5, tzinfo=UTC)) is None


def test_Given_same_host_and_name_Then_one_class_whatever_the_spacing() -> None:
    assert classes.batch_key("h", "Badminton  Coaching", "Kondapur") == classes.batch_key("h", "badminton coaching", "kondapur")


def test_Given_a_course_Then_it_may_run_longer_than_an_event() -> None:
    start, end = datetime(2027, 1, 4, tzinfo=UTC), datetime(2027, 3, 1, tzinfo=UTC)
    assert activity.invalid_format("bootcamp", None, start, end) == []
    assert activity.invalid_format("workshop", None, start, end) == ["time_end"]


def test_Given_files_by_their_first_bytes_Then_only_real_audio_and_video_are_taken() -> None:
    import io

    from app.components.activity import intro

    class U:
        def __init__(self, data: bytes) -> None:
            self.file = io.BytesIO(data)

    assert intro.sniff("video", U(b"\x00\x00\x00\x18ftypmp42")) == ".mp4"
    assert intro.sniff("voice", U(b"\x1a\x45\xdf\xa3........")) == ".weba"
    for kind, data in (("video", b"<html>hello</html>"), ("photo", b"\x1a\x45\xdf\xa3"), ("voice", b"%PDF-1.7 ....")):
        try:
            intro.sniff(kind, U(data))
        except intro.NotAccepted:
            continue
        raise AssertionError((kind, data))
