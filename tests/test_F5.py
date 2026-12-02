from datamodel import load_seed_data
from f5_filter import f5


def test_f5_normal_pass_with_conflict_filtered() -> None:
    """T01 [正常] 多條件篩選成功 + 自動剔除衝堂選修"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS001", "CS003"],   # 程式設計(3學分) + 國文(2學分)
        hope_clas=["CS002", "CS015"],   # CS002(衝堂) + CS015(基本設計 3學分)
        min_credits=6,
        max_credits=12,
        not_time=["1-1"],
        preference_time=["2", "4"],
    )
    #自動化驗收
    assert res["ok"] is True
    assert res["total_credits"] == 8
    assert any("希望修習的課程CS002與必修課程衝堂" in msg for msg in res["cant"])
    selected_codes = [c.code for c in res["selected_courses"]]
    assert selected_codes == ["CS001", "CS003", "CS015"]

def test_f5_course_full_fails() -> None:
    """T02 [錯誤] 必修課程額滿導致失敗，希望課程額滿僅提醒"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS014"],  # 體育(2) 50/50 已額滿
        hope_clas=["CS011"],  # 物理實驗 30/30 已額滿
        min_credits=2,
        max_credits=10,
    )
    assert res["ok"] is False
    assert "必修課程CS014人數已額滿" in res["error"]
    assert "希望修習的課程CS011人數已額滿" in res["cant"]

def test_f5_must_courses_conflict_fails() -> None:
    """T03 [錯誤] 兩門必修課程互相衝堂"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS008", "CS016"],  # 皆在 1-3 上課
        min_credits=5,
        max_credits=15,
    )
    assert res["ok"] is False
    assert any("必修課程CS008與CS016衝堂" in err for err in res["error"])

def test_f5_contradictory_conditions_fails() -> None:
    """T04 [矛盾] 必修撞到不可上課時段與非偏好星期"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS004"],  # 英文時段 1-5, 1-6
        min_credits=2,
        max_credits=10,
        not_time=["1-5"],
        preference_time=["3", "5"],
    )
    assert res["ok"] is False
    assert "必修課程CS004在不可上課時段" in res["error"]
    assert "必修課程CS004不在偏好星期" in res["error"]


def test_f5_insufficient_credits_fails() -> None:
    """T05 [錯誤] 總學分低於最低學分下限"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS003"],  # 2學分
        hope_clas=["CS019"],  # 2學分
        min_credits=10,
        max_credits=20,
        preference_time=["4"],
    )
    assert res["ok"] is False
    assert "總學分4低於最低學分10" in res["error"]


def test_f5_empty_hope_auto_fills_credits() -> None:
    """T06 [邊界] 希望清單留白，系統自動從全校撈課補滿學分"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS001"],  # 3學分
        hope_clas=[],         # 留白
        min_credits=8,
        max_credits=10,
        preference_time=["2", "4"],
    )
    assert res["ok"] is True
    assert 8 <= res["total_credits"] <= 10


def test_f5_exceed_max_credits_skips_hope() -> None:
    """T07 [邊界] 選修加入後超過最高學分上限時自動剔除"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS001", "CS005", "CS006"],  # 共 9 學分
        hope_clas=["CS003"],                    # 再加 2 學分會變 11 (> 10)
        min_credits=6,
        max_credits=10,
    )
    assert res["ok"] is True
    assert res["total_credits"] == 9
    assert "希望修習的課程CS003學分超過最高學分10" in res["cant"]


def test_f5_nonexistent_course_fails() -> None:
    """T08 [錯誤] 輸入不存在的課程代碼"""
    seed, _ = load_seed_data()
    res = f5(
        seed.courses,
        must_clas=["CS999"],
        hope_clas=["CS888"],
    )
    assert res["ok"] is False
    assert "必修課程CS999不存在" in res["error"]
    assert "希望修習的課程CS888不存在" in res["cant"]
