import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from datamodel import (
    Activity,
    Classroom,
    Course,
    SeedData,
    Student,
    ValidationError,
)

T = TypeVar("T")


def save_to_json(
    directory: str | Path,
    courses: dict[str, Course],
    students: dict[str, Student],
    classrooms: dict[str, Classroom],
    activities: dict[str, Activity],
) -> None:
    """將課程、學生、教室與活動序列化並儲存為 JSON 檔案"""
    target_dir = Path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)

    payloads: dict[str, list[dict[str, Any]]] = {
        "courses.json": [c.to_dict() for c in courses.values()],
        "students.json": [s.to_dict() for s in students.values()],
        "classrooms.json": [r.to_dict() for r in classrooms.values()],
        "activities.json": [a.to_dict() for a in activities.values()],
    }

    for filename, records in payloads.items():
        file_path = target_dir / filename
        file_path.write_text(
            json.dumps(records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def _load_entity_file(
    file_path: Path,
    from_dict_fn: Callable[[dict[str, Any]], T],
    id_getter: Callable[[T], str],
    warnings: list[str],
) -> dict[str, T]:
    """單檔容錯讀取：捕捉缺檔、JSON 損毀、單筆格式錯誤與重複主鍵"""
    result: dict[str, T] = {}
    if not file_path.exists():
        warnings.append(f"找不到檔案: {file_path.name}")
        return result

    try:
        raw_text = file_path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        warnings.append(f"讀取 {file_path.name} 失敗: {exc}")
        return result

    if not isinstance(data, list):
        warnings.append(f"{file_path.name} 頂層結構必須為陣列")
        return result

    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            warnings.append(f"{file_path.name} 第 {idx + 1} 筆資料非物件格式，已略過")
            continue
        try:
            entity = from_dict_fn(item)
        except ValidationError as exc:
            bad_id = next(iter(item.values()), f"第{idx + 1}筆")
            warnings.append(f"{file_path.name} 略過無效紀錄 ({bad_id}): {exc}")
            continue

        entity_id = id_getter(entity)
        if entity_id in result:
            warnings.append(f"{file_path.name} 發現重複主鍵 {entity_id}，已保留第一筆")
            continue
        result[entity_id] = entity

    return result


def load_from_json(directory: str | Path) -> tuple[SeedData, list[str]]:
    """從指定資料夾容錯載入所有資料集合"""
    target_dir = Path(directory)
    warnings: list[str] = []

    courses = _load_entity_file(
        target_dir / "courses.json", Course.from_dict, lambda c: c.code, warnings
    )
    students = _load_entity_file(
        target_dir / "students.json", Student.from_dict, lambda s: s.student_id, warnings
    )
    classrooms = _load_entity_file(
        target_dir / "classrooms.json", Classroom.from_dict, lambda r: r.room_id, warnings
    )
    activities = _load_entity_file(
        target_dir / "activities.json", Activity.from_dict, lambda a: a.activity_id, warnings
    )

    return (
        SeedData(
            courses=courses,
            students=students,
            classrooms=classrooms,
            activities=activities,
        ),
        warnings,
    )
