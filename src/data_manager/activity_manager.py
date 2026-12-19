"""Single-table CRUD and query helpers for Activity records."""

from datetime import date, datetime, time

from datamodel import Activity, DuplicateIdError, NotFoundError, ValidationError


def create_activity(
    activity_id: str,
    name: str,
    date: date,
    start_time: time,
    end_time: time,
    category: str,
    capacity: int,
    registered: int,
    required_equipment: list[str],
    room: str | None = None,
) -> Activity:
    """建立並回傳一個新的 Activity 實體。"""
    return Activity(
        activity_id=activity_id,
        name=name,
        date=date,
        start_time=start_time,
        end_time=end_time,
        category=category,
        capacity=capacity,
        registered=registered,
        required_equipment=required_equipment,
        room=room,
    )


def add_activity(
    activities: dict[str, Activity],
    activity: Activity,
) -> None:
    """將一筆 Activity 加入字典中，若 activity_id 重複則拋出 DuplicateIdError。"""
    if activity.activity_id in activities:
        raise DuplicateIdError(f"活動代號 {activity.activity_id} 已經在活動清單內；")
    activities[activity.activity_id] = activity


def find_activity_by_id(
    activities: dict[str, Activity],
    activity_id: str,
) -> Activity:
    """依據活動代號查詢對應的 Activity 物件，不存在則拋出 NotFoundError。"""
    if activity_id not in activities:
        raise NotFoundError(f"活動代號 {activity_id} 不在活動清單內；")
    return activities[activity_id]


def replace_activity(
    activities: dict[str, Activity],
    new_activity: Activity,
) -> None:
    """以新的 Activity 物件就地替換既有活動（主鍵不可變更）。"""
    if new_activity.activity_id not in activities:
        raise NotFoundError(f"活動代號 {new_activity.activity_id} 不在活動清單內；")
    activities[new_activity.activity_id] = new_activity


def delete_activity(
    activities: dict[str, Activity],
    activity_id: str,
) -> None:
    """依據活動代號從活動清單中移除指定活動，不存在則拋出 NotFoundError。"""
    if activity_id not in activities:
        raise NotFoundError(f"活動代號 {activity_id} 不在活動清單內；")
    activities.pop(activity_id)


def find_activities_by_date(
    activities: dict[str, Activity],
    target_date: date,
) -> list[str]:
    """依活動日期篩選活動，回傳保留插入順序的新活動代號清單。"""
    if not isinstance(target_date, date) or isinstance(target_date, datetime):
        raise ValidationError("target_date 必須為 datetime.date（不可為 datetime.datetime）")
    return [act_id for act_id, act in activities.items() if act.date == target_date]


def find_activities_by_name(
    activities: dict[str, Activity],
    keyword: str,
) -> list[str]:
    """依活動名稱關鍵字子字串比對篩選活動，回傳保留插入順序的新活動代號清單。"""
    if not isinstance(keyword, str) or keyword.strip() == "":
        raise ValidationError("keyword 必須為非空白字串")
    return [act_id for act_id, act in activities.items() if keyword in act.name]
