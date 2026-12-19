"""Unit tests for data_manager.activity_manager."""

from datetime import date, datetime, time

import pytest

from data_manager import activity_manager
from datamodel import Activity, DuplicateIdError, NotFoundError, ValidationError


def _make_activity(**overrides: object) -> Activity:
    defaults: dict[str, object] = {
        "activity_id": "A001",
        "name": "Python 程式設計工作坊",
        "date": date(2026, 10, 20),
        "start_time": time(14, 10),
        "end_time": time(16, 0),
        "category": "講座",
        "capacity": 30,
        "registered": 0,
        "required_equipment": ["投影機", "麥克風"],
        "room": None,
    }
    defaults.update(overrides)
    return Activity(**defaults)  # type: ignore[arg-type]


def test_create_activity_defaults_and_fields() -> None:
    act = activity_manager.create_activity(
        activity_id="A011",
        name="資料結構講座",
        date=date(2026, 10, 20),
        start_time=time(14, 10),
        end_time=time(16, 0),
        category="講座",
        capacity=50,
        registered=5,
        required_equipment=["投影機"],
    )
    assert isinstance(act, Activity)
    assert act.activity_id == "A011"
    assert act.name == "資料結構講座"
    assert act.date == date(2026, 10, 20)
    assert act.start_time == time(14, 10)
    assert act.end_time == time(16, 0)
    assert act.category == "講座"
    assert act.capacity == 50
    assert act.registered == 5
    assert act.required_equipment == ["投影機"]
    assert act.room is None


def test_create_activity_with_room() -> None:
    act = activity_manager.create_activity(
        activity_id="A012",
        name="AI 工作坊",
        date=date(2026, 10, 21),
        start_time=time(9, 0),
        end_time=time(12, 0),
        category="工作坊",
        capacity=40,
        registered=10,
        required_equipment=[],
        room="E101",
    )
    assert act.room == "E101"
    assert act.required_equipment == []


def test_create_activity_invalid_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        activity_manager.create_activity(
            activity_id="   ",
            name="無效活動",
            date=date(2026, 10, 20),
            start_time=time(14, 10),
            end_time=time(16, 0),
            category="講座",
            capacity=30,
            registered=0,
            required_equipment=[],
        )

    with pytest.raises(ValidationError):
        activity_manager.create_activity(
            activity_id="A013",
            name="時間錯誤",
            date=date(2026, 10, 20),
            start_time=time(16, 0),
            end_time=time(14, 0),
            category="講座",
            capacity=30,
            registered=0,
            required_equipment=[],
        )


def test_add_activity_inserts_and_rejects_duplicate() -> None:
    activities: dict[str, Activity] = {}
    first = _make_activity(activity_id="A001", name="原活動")
    duplicate = _make_activity(activity_id="A001", name="重複活動")

    activity_manager.add_activity(activities, first)
    assert activities["A001"] is first

    with pytest.raises(DuplicateIdError):
        activity_manager.add_activity(activities, duplicate)

    assert activities["A001"] is first
    assert len(activities) == 1


def test_find_activity_by_id_found_and_not_found() -> None:
    act = _make_activity(activity_id="A001")
    activities = {"A001": act}

    assert activity_manager.find_activity_by_id(activities, "A001") is act

    with pytest.raises(NotFoundError):
        activity_manager.find_activity_by_id(activities, "A999")


def test_replace_activity_updates_and_rejects_missing() -> None:
    original = _make_activity(activity_id="A001", name="舊名稱", capacity=30)
    other = _make_activity(activity_id="A002", name="其他活動")
    activities = {"A001": original, "A002": other}

    updated = _make_activity(activity_id="A001", name="新名稱", capacity=50, room="E202")
    activity_manager.replace_activity(activities, updated)
    assert activities["A001"] is updated
    assert activities["A002"] is other

    missing = _make_activity(activity_id="A999", name="不存在")
    snapshot = dict(activities)
    with pytest.raises(NotFoundError):
        activity_manager.replace_activity(activities, missing)
    assert activities == snapshot


def test_replace_activity_accepts_only_two_args() -> None:
    act = _make_activity(activity_id="A001")
    activities = {"A001": act}
    with pytest.raises(TypeError):
        activity_manager.replace_activity(activities, "A001", act)  # type: ignore[misc]


def test_delete_activity_removes_and_rejects_missing() -> None:
    a1 = _make_activity(activity_id="A001")
    a2 = _make_activity(activity_id="A002")
    activities = {"A001": a1, "A002": a2}

    activity_manager.delete_activity(activities, "A001")
    assert "A001" not in activities
    assert activities == {"A002": a2}

    with pytest.raises(NotFoundError):
        activity_manager.delete_activity(activities, "A001")
    assert activities == {"A002": a2}


def test_find_activities_by_date_preserves_order_and_returns_fresh_list() -> None:
    target = date(2026, 10, 20)
    activities = {
        "A003": _make_activity(activity_id="A003", date=target),
        "A001": _make_activity(activity_id="A001", date=date(2026, 10, 21)),
        "A002": _make_activity(activity_id="A002", date=target),
    }

    first_result = activity_manager.find_activities_by_date(activities, target)
    second_result = activity_manager.find_activities_by_date(activities, target)
    assert first_result == ["A003", "A002"]
    assert first_result is not second_result
    first_result.append("MUTATED")
    assert second_result == ["A003", "A002"]

    assert activity_manager.find_activities_by_date(activities, date(2026, 12, 31)) == []


@pytest.mark.parametrize(
    "bad_date",
    [
        datetime(2026, 10, 20, 14, 0),
        "2026-10-20",
        None,
        20261020,
    ],
)
def test_find_activities_by_date_rejects_invalid_target_date(bad_date: object) -> None:
    activities = {"A001": _make_activity()}
    with pytest.raises(ValidationError):
        activity_manager.find_activities_by_date(activities, bad_date)  # type: ignore[arg-type]


def test_find_activities_by_name_substring_order_and_fresh_list() -> None:
    activities = {
        "A010": _make_activity(activity_id="A010", name="Python 入門"),
        "A002": _make_activity(activity_id="A002", name="Java 進階"),
        "A005": _make_activity(activity_id="A005", name="進階 Python 實戰"),
    }

    first_result = activity_manager.find_activities_by_name(activities, "Python")
    second_result = activity_manager.find_activities_by_name(activities, "Python")
    assert first_result == ["A010", "A005"]
    assert first_result is not second_result
    first_result.clear()
    assert second_result == ["A010", "A005"]

    assert activity_manager.find_activities_by_name(activities, "Rust") == []
    assert activity_manager.find_activities_by_name({}, "Python") == []


@pytest.mark.parametrize("bad_keyword", ["", "   ", "\t\n", None, 123, ["Python"]])
def test_find_activities_by_name_rejects_invalid_keyword(bad_keyword: object) -> None:
    activities = {"A001": _make_activity()}
    with pytest.raises(ValidationError):
        activity_manager.find_activities_by_name(activities, bad_keyword)  # type: ignore[arg-type]
