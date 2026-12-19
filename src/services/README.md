# services模組 - 各種抽象服務的模組

## 簡介

本模組包含三個子模組：`conflict_checker`（時段排序、時段重疊比對、學生與教室佔用時段彙整，以及活動時間重疊判斷）、`activity_service`（跨表活動修改重驗、多人報名容量檢核與取消同步清理）、`classroom_allocator`（教室衝堂檢查、場地評估／篩選、未滿足條件診斷與配置）。

會丟出兩種錯誤：

- `ValidationError`（時段格式或參數不合法、超額報名或場地條件未滿足時拋出）
- `NotFoundError`（學生已選課程或已報名活動代號、目標活動或教室不存在於主集合時拋出）

錯誤的實作在 `datamodel` 而非本模組

使用以下方式導入：

```python
from services import activity_service, classroom_allocator, conflict_checker
```

詳細的函式介紹參考以下內容

## conflict_checker.py

### 1. `sort_slots`

驗證並依 `(星期, 節次)` 升冪排序時段清單，回傳新清單（不修改原清單）。

- **函式簽名**：

  ```python
  def sort_slots(
      slots: list[str],
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `slots` | `list[str]` | 欲驗證與排序的時段清單，每筆須為 `"<DAYS>-<PERIODS>"` 格式字串 |

- **回傳值**：`list[str]` — 依 `(星期, 節次)` 排序後的全新時段清單（保留重複值，不修改原 `slots`）。
- **拋出例外**：
  - `ValidationError`：當 `slots` 非 `list` 或包含不合法時段格式時拋出（一次收集全部錯誤）。
- **使用範例**：

  ```python
  from services import conflict_checker

  ordered = conflict_checker.sort_slots(["2-a", "1-3", "2-9"])
  # ["1-3", "2-9", "2-a"]
  ```

---

### 2. `find_overlapping_slots`

比對兩組時段清單，回傳去重且排序後的交集清單（無重疊回傳 `[]`）。

- **函式簽名**：

  ```python
  def find_overlapping_slots(
      slots_a: list[str],
      slots_b: list[str],
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `slots_a` | `list[str]` | 第一組時段清單 |
  | `slots_b` | `list[str]` | 第二組時段清單 |

- **回傳值**：`list[str]` — 兩組時段的交集（去重且依 `(星期, 節次)` 排序）；無重疊回傳 `[]`。
- **拋出例外**：
  - `ValidationError`：當 `slots_a` 或 `slots_b` 非 `list` 或含不合法時段格式時拋出。
- **使用範例**：

  ```python
  from services import conflict_checker

  overlap = conflict_checker.find_overlapping_slots(
      ["2-8", "2-9", "2-a"],
      ["2-7", "2-8"],
  )
  # ["2-8"]
  ```

---

### 3. `has_slot_conflict`

判斷兩組時段清單是否存在任何重疊時段。

- **函式簽名**：

  ```python
  def has_slot_conflict(
      slots_a: list[str],
      slots_b: list[str],
  ) -> bool
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `slots_a` | `list[str]` | 第一組時段清單 |
  | `slots_b` | `list[str]` | 第二組時段清單 |

- **回傳值**：`bool` — 存在至少一個重疊時段回傳 `True`，否則回傳 `False`。
- **拋出例外**：
  - `ValidationError`：當 `slots_a` 或 `slots_b` 非 `list` 或含不合法時段格式時拋出。
- **使用範例**：

  ```python
  from services import conflict_checker

  is_conflict = conflict_checker.has_slot_conflict(
      ["1-1", "1-2"],
      ["2-1", "2-2"],
  )
  # False
  ```

---

### 4. `find_slot_conflicts`

比對目標時段與所有佔用者的時段，回傳 `{佔用者ID: 排序後的重疊時段}`（只含有重疊的項目、保留 `occupied` 插入順序，無衝突回傳 `{}`）。

- **函式簽名**：

  ```python
  def find_slot_conflicts(
      target_slots: list[str],
      occupied: dict[str, list[str]],
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `target_slots` | `list[str]` | 欲檢查的目標時段清單 |
  | `occupied` | `dict[str, list[str]]` | 已佔用時段字典，key 為佔用者 ID，value 為其時段清單 |

- **回傳值**：`dict[str, list[str]]` — 僅包含有重疊的項目 `{佔用者ID: 排序後的重疊時段}`，保留 `occupied` 插入順序；無衝突回傳 `{}`。
- **拋出例外**：
  - `ValidationError`：當 `target_slots` 非法、`occupied` 非 `dict`，或 `occupied` 任一 value 非 `list`／含不合法時段時拋出（一次收集全部錯誤）。
- **使用範例**：

  ```python
  from services import conflict_checker

  occupied = {
      "CS001": ["2-8", "2-9", "2-a"],
      "A01": ["2-7"],
  }
  conflicts = conflict_checker.find_slot_conflicts(["2-7", "2-8"], occupied)
  # {"CS001": ["2-8"], "A01": ["2-7"]}
  ```

---

### 5. `collect_student_occupancy`

彙整學生已選課程與已報名活動的時段為佔用字典（課程依 `enrolled_courses` 順序在前、活動依 `enrolled_activities` 順序在後，各值為時段清單副本）。

- **函式簽名**：

  ```python
  def collect_student_occupancy(
      student: Student,
      courses: dict[str, Course],
      activities: dict[str, Activity],
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student` | `Student` | 欲彙整時段的學生物件 |
  | `courses` | `dict[str, Course]` | 系統課程主字典（以課程代號為 key） |
  | `activities` | `dict[str, Activity]` | 系統活動主字典（以活動代號為 key） |

- **回傳值**：`dict[str, list[str]]` — 以課程代號／活動代號為 key、對應時段清單副本為 value 的佔用字典。
- **拋出例外**：
  - `NotFoundError`：當任一已選課程或已報名活動代號不存在於 `courses` 或 `activities` 時拋出。
- **使用範例**：

  ```python
  from datamodel import load_seed_data
  from services import conflict_checker

  seed, _ = load_seed_data()
  student = seed.students["1150101"]
  occupied = conflict_checker.collect_student_occupancy(
      student, seed.courses, seed.activities
  )
  ```

---

### 6. `collect_room_occupancy`

收集指定教室的課程與活動佔用時段（課程在前、活動在後，各自保留原字典插入順序；略過 `room is None` 的活動與 `exclude_ids` 中的代號，各值為時段清單副本）。

- **函式簽名**：

  ```python
  def collect_room_occupancy(
      room: str,
      courses: dict[str, Course],
      activities: dict[str, Activity],
      exclude_ids: set[str] | None = None,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `room` | `str` | 欲查詢的教室代號（去掉前後空白後不可為空） |
  | `courses` | `dict[str, Course]` | 系統課程主字典（以課程代號為 key） |
  | `activities` | `dict[str, Activity]` | 系統活動主字典（以活動代號為 key） |
  | `exclude_ids` | `set[str] \| None` | 欲排除的課程或活動代號集合（預設 `None` 表示不排除） |

- **回傳值**：`dict[str, list[str]]` — 該教室的時段佔用字典（課程在前、活動在後，各值為時段清單副本）。
- **拋出例外**：
  - `ValidationError`：當 `room` 非 `str` 或去掉前後空白後為空字串時拋出。
- **使用範例**：

  ```python
  from datamodel import load_seed_data
  from services import conflict_checker

  seed, _ = load_seed_data()
  room_occupied = conflict_checker.collect_room_occupancy(
      "06206",
      seed.courses,
      seed.activities,
      exclude_ids={"CS001"},
  )
  ```

---

### 7. `activities_overlap`

比較兩項活動的日期與起訖時間，判斷是否重疊（同一天且 `max(start_time) < min(end_time)` 回傳 `True`，端點相接回傳 `False`）。

- **函式簽名**：

  ```python
  def activities_overlap(
      a: Activity,
      b: Activity,
  ) -> bool
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `a` | `Activity` | 第一項活動實體 |
  | `b` | `Activity` | 第二項活動實體 |

- **回傳值**：`bool` — 兩項活動時間重疊回傳 `True`，否則回傳 `False`。
- **使用範例**：

  ```python
  from datamodel import load_seed_data
  from services import conflict_checker

  seed, _ = load_seed_data()
  is_overlap = conflict_checker.activities_overlap(
      seed.activities["A01"],
      seed.activities["A02"],
  )
  ```

## activity_service.py

> 狀態：規劃中，尚未實作。

### 1. `update_activity`

以新的 `Activity` 就地更新既有活動（主鍵 `activity_id` 不可變更），並驗證 `registered <= capacity` 及已配置教室的容量、設備與時段衝突，全部通過才寫入。

- **函式簽名**：

  ```python
  def update_activity(
      activities: dict[str, Activity],
      new_activity: Activity,
      classrooms: dict[str, Classroom],
      courses: dict[str, Course],
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activities` | `dict[str, Activity]` | 儲存活動的字典 |
  | `new_activity` | `Activity` | 用於覆蓋的新活動物件（以 `new_activity.activity_id` 對應既有活動） |
  | `classrooms` | `dict[str, Classroom]` | 系統教室主字典 |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `new_activity.activity_id` 不存在於 `activities`，或 `new_activity.room` 非 `None` 且不存在於 `classrooms` 時拋出（原字典保持不變）。
  - `ValidationError`：當 `new_activity.registered > new_activity.capacity` 或已配置教室未滿足容量／設備／時段條件時一次收集並拋出（原字典保持不變）。
- **使用範例**：

  ```python
  from services import activity_service

  activity_service.update_activity(
      activities, updated_act, seed.classrooms, seed.courses
  )
  ```

---

### 2. `register_for_activity`

為活動增加報名人數（支援多人報名 `count >= 1`），檢核活動容量與已配置教室容量後就地更新 `activity.registered`。

- **函式簽名**：

  ```python
  def register_for_activity(
      activities: dict[str, Activity],
      activity_id: str,
      classrooms: dict[str, Classroom],
      count: int = 1,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activities` | `dict[str, Activity]` | 儲存活動的字典 |
  | `activity_id` | `str` | 欲報名的活動代號 |
  | `classrooms` | `dict[str, Classroom]` | 系統教室主字典；當活動已配置教室時，強制檢查不超過教室容量 |
  | `count` | `int` | 本次增加的報名人數（預設 `1`，須為非 `bool` 且 `>= 1` 的整數） |

- **回傳值**：`None`
- **拋出例外**：
  - `ValidationError`：當 `count` 非法，或報名後人數超過 `activity.capacity` 或 `classrooms[activity.room].capacity` 時一次收集並拋出。
  - `NotFoundError`：當 `activity_id` 不存在於 `activities`，或活動已配置之 `room` 不存在於 `classrooms` 時拋出。
- **使用範例**：

  ```python
  from services import activity_service

  activity_service.register_for_activity(
      activities, "A011", seed.classrooms, count=5
  )
  ```

---

### 3. `cancel_activity`

取消並從活動清單中移除指定活動；若傳入 `students`，會同步移除所有學生 `enrolled_activities` 中的該活動代號。

- **函式簽名**：

  ```python
  def cancel_activity(
      activities: dict[str, Activity],
      activity_id: str,
      students: dict[str, Student] | None = None,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activities` | `dict[str, Activity]` | 儲存活動的字典 |
  | `activity_id` | `str` | 欲取消的活動代號 |
  | `students` | `dict[str, Student] \| None` | 選填，學生主字典；傳入時會同步清理 `enrolled_activities` 內的 `activity_id` |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `activity_id` 不存在於 `activities` 中時拋出（`activities` 與 `students` 皆保持不變）。
- **使用範例**：

  ```python
  activity_service.cancel_activity(activities, "A011", students=seed.students)
  ```

## classroom_allocator.py

> 狀態：規劃中，尚未實作。

### 1. `check_room_conflicts`

檢查指定教室在活動時段內與既有課程或其他活動的衝突，自動排除 `activity.activity_id` 及 `exclude_ids`。

- **函式簽名**：

  ```python
  def check_room_conflicts(
      activity: Activity,
      room_id: str,
      courses: dict[str, Course],
      activities: dict[str, Activity],
      exclude_ids: set[str] | None = None,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activity` | `Activity` | 欲檢查場地衝突的活動實體 |
  | `room_id` | `str` | 欲檢查的教室代號（去掉前後空白後不可為空） |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |
  | `activities` | `dict[str, Activity]` | 系統活動主字典 |
  | `exclude_ids` | `set[str] \| None` | 額外排除的課程或活動代號集合（預設 `None`） |

- **回傳值**：`dict[str, list[str]]` — `{佔用者代號: 重疊節次清單}`（課程在前、活動在後；課間休息重疊的活動其值為 `[]`；無衝突回傳 `{}`）。
- **拋出例外**：
  - `ValidationError`：當 `room_id` 非非空字串或 `exclude_ids` 非 `set | None` 時拋出。
- **使用範例**：

  ```python
  from services import classroom_allocator

  conflicts = classroom_allocator.check_room_conflicts(
      act, "06206", seed.courses, activities
  )
  ```

---

### 2. `evaluate_classroom`

檢查單一教室的容量、設備與時段衝突三項條件，回傳所有未滿足條件的說明清單。

- **函式簽名**：

  ```python
  def evaluate_classroom(
      activity: Activity,
      classroom: Classroom,
      courses: dict[str, Course],
      activities: dict[str, Activity],
      exclude_ids: set[str] | None = None,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activity` | `Activity` | 欲配置場地的活動實體 |
  | `classroom` | `Classroom` | 欲評估的教室實體 |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |
  | `activities` | `dict[str, Activity]` | 系統活動主字典 |
  | `exclude_ids` | `set[str] \| None` | 額外排除的課程或活動代號集合（預設 `None`） |

- **回傳值**：`list[str]` — 未滿足條件說明清單（全部符合時回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `exclude_ids` 非 `set | None` 時拋出。
- **使用範例**：

  ```python
  reasons = classroom_allocator.evaluate_classroom(
      act, seed.classrooms["03303"], seed.courses, activities
  )
  ```

---

### 3. `find_suitable_classrooms`

篩選所有滿足容量、設備與時段條件的教室，依 `classrooms` 插入順序回傳教室代號清單 `list[str]`。

- **函式簽名**：

  ```python
  def find_suitable_classrooms(
      activity: Activity,
      classrooms: dict[str, Classroom],
      courses: dict[str, Course],
      activities: dict[str, Activity],
      exclude_ids: set[str] | None = None,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activity` | `Activity` | 欲篩選場地的活動實體 |
  | `classrooms` | `dict[str, Classroom]` | 系統教室主字典 |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |
  | `activities` | `dict[str, Activity]` | 系統活動主字典 |
  | `exclude_ids` | `set[str] \| None` | 額外排除的課程或活動代號集合（預設 `None`） |

- **回傳值**：`list[str]` — 合適教室的代號清單（無合適教室回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `exclude_ids` 非 `set | None` 時拋出。
- **使用範例**：

  ```python
  suitable_rooms = classroom_allocator.find_suitable_classrooms(
      act, seed.classrooms, seed.courses, activities
  )
  ```

---

### 4. `diagnose_unmet_conditions`

彙整所有不合適教室的未滿足條件明細（依 `classrooms` 插入順序）。

- **函式簽名**：

  ```python
  def diagnose_unmet_conditions(
      activity: Activity,
      classrooms: dict[str, Classroom],
      courses: dict[str, Course],
      activities: dict[str, Activity],
      exclude_ids: set[str] | None = None,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activity` | `Activity` | 欲診斷場地的活動實體 |
  | `classrooms` | `dict[str, Classroom]` | 系統教室主字典 |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |
  | `activities` | `dict[str, Activity]` | 系統活動主字典 |
  | `exclude_ids` | `set[str] \| None` | 額外排除的課程或活動代號集合（預設 `None`） |

- **回傳值**：`dict[str, list[str]]` — `{room_id: [未滿足條件說明, ...]}`（全部教室皆合適時回傳 `{}`）。
- **拋出例外**：
  - `ValidationError`：當 `exclude_ids` 非 `set | None` 時拋出。
- **使用範例**：

  ```python
  unmet = classroom_allocator.diagnose_unmet_conditions(
      act, seed.classrooms, seed.courses, activities
  )
  ```

---

### 5. `allocate_classroom`

驗證容量、設備與時段衝突全部通過後，為指定活動配置指定教室（就地更新 `activities[activity_id].room`）。

- **函式簽名**：

  ```python
  def allocate_classroom(
      activities: dict[str, Activity],
      activity_id: str,
      room_id: str,
      classrooms: dict[str, Classroom],
      courses: dict[str, Course],
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `activities` | `dict[str, Activity]` | 儲存活動的字典 |
  | `activity_id` | `str` | 欲配置教室的活動代號 |
  | `room_id` | `str` | 欲配置的教室代號 |
  | `classrooms` | `dict[str, Classroom]` | 系統教室主字典 |
  | `courses` | `dict[str, Course]` | 系統課程主字典 |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `activity_id` 不存在於 `activities` 或 `room_id` 不存在於 `classrooms` 時拋出。
  - `ValidationError`：當 `evaluate_classroom` 回傳非空清單時，將所有未滿足條件包入 `ValidationError` 拋出（原活動 `room` 保持不變）。
- **使用範例**：

  ```python
  classroom_allocator.allocate_classroom(
      activities, "A011", "06206", seed.classrooms, seed.courses
  )
  ```
