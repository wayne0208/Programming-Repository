import json
from pathlib import Path

from datamodel import load_seed_data
from f6_storage import load_from_json, save_to_json


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    """T01 [正常] 儲存資料為 JSON 後，重新載入應與原資料完全一致"""
    seed, _ = load_seed_data()
    save_dir = tmp_path / "saved_data"

    save_to_json(save_dir, seed.courses, seed.students, seed.classrooms, seed.activities)

    loaded, warnings = load_from_json(save_dir)
    assert warnings == []
    assert loaded.courses == seed.courses
    assert loaded.students == seed.students
    assert loaded.classrooms == seed.classrooms
    assert loaded.activities == seed.activities
    #測試內容：把模擬資料（課程、學生、教室、活動）存成 JSON 檔案後，再重新讀取回來，檢查警告清單必須為空，且讀回來的資料與原本一模一樣


def test_save_auto_creates_directory(tmp_path: Path) -> None:
    """T02 [邊界] 目標資料夾尚未存在時，存檔應自動建立多層目錄"""
    seed, _ = load_seed_data()
    nested_dir = tmp_path / "level1" / "level2"

    save_to_json(nested_dir, seed.courses, seed.students, seed.classrooms, seed.activities)

    assert (nested_dir / "courses.json").exists()
    assert (nested_dir / "students.json").exists()
    assert (nested_dir / "classrooms.json").exists()
    assert (nested_dir / "activities.json").exists()
    #測試內容：故意指定一個還沒建立的多層資料夾路徑（level1/level2），測試存檔功能會不會自動建立資料夾並成功生出 4 個 JSON 檔，而不會報錯。


def test_load_missing_directory_returns_empty_with_warnings(tmp_path: Path) -> None:
    """T03 [邊界] 讀取不存在的目錄時，不應崩潰並回傳空集合與警告"""
    missing_dir = tmp_path / "nonexistent"

    loaded, warnings = load_from_json(missing_dir)
    assert loaded.courses == {}
    assert loaded.students == {}
    assert len(warnings) == 4


def test_load_corrupted_json_does_not_crash(tmp_path: Path) -> None:
    """T04 [錯誤] JSON 檔案內容損毀（語法錯誤）時，應捕捉例外並記錄警告"""
    corrupt_dir = tmp_path / "corrupt"
    corrupt_dir.mkdir()
    (corrupt_dir / "courses.json").write_text("{bad json format!!!", encoding="utf-8")

    loaded, warnings = load_from_json(corrupt_dir)
    assert loaded.courses == {}
    assert any("courses.json" in w for w in warnings)


def test_load_skips_invalid_single_record_without_crashing(tmp_path: Path) -> None:
    """T05 [錯誤] 單筆資料格式錯誤（如學分為 0）時，僅略過該筆並保留其餘合法資料"""
    seed, _ = load_seed_data()
    mixed_dir = tmp_path / "mixed"
    save_to_json(mixed_dir, seed.courses, seed.students, seed.classrooms, seed.activities)

    courses_file = mixed_dir / "courses.json"
    raw_list = json.loads(courses_file.read_text(encoding="utf-8"))
    bad_record = dict(raw_list[0])
    bad_record["code"] = "BAD999"
    bad_record["credits"] = 0
    raw_list.append(bad_record)
    courses_file.write_text(json.dumps(raw_list, ensure_ascii=False), encoding="utf-8")

    loaded, warnings = load_from_json(mixed_dir)
    assert "BAD999" not in loaded.courses
    assert "CS001" in loaded.courses
    assert len(loaded.courses) == len(seed.courses)
    assert any("BAD999" in w for w in warnings)


def test_load_skips_duplicate_id_and_warns(tmp_path: Path) -> None:
    """T06 [錯誤] 檔案內出現重複主鍵 ID 時，保留第一筆並記錄警告"""
    seed, _ = load_seed_data()
    dup_dir = tmp_path / "dup"
    save_to_json(dup_dir, seed.courses, seed.students, seed.classrooms, seed.activities)

    courses_file = dup_dir / "courses.json"
    raw_list = json.loads(courses_file.read_text(encoding="utf-8"))
    raw_list.append(dict(raw_list[0]))
    courses_file.write_text(json.dumps(raw_list, ensure_ascii=False), encoding="utf-8")

    loaded, warnings = load_from_json(dup_dir)
    assert len(loaded.courses) == len(seed.courses)
    assert any("重複" in w or "CS001" in w for w in warnings)

