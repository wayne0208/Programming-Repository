# services模組 - 各種抽象服務的模組

## 簡介

`conflict_checker` 提供時段排序、時段重疊比對、學生與教室佔用時段彙整，以及活動時間重疊判斷等共用函式（時段格式為 `"<DAYS>-<PERIODS>"`，節次依 `datamodel.PERIODS` `"123456789abc"` 排序）。

會丟出兩種錯誤：

- `ValidationError`（時段格式或參數不合法時拋出）
- `NotFoundError`（學生已選課程或已報名活動代號不存在於主集合時拋出）

錯誤的實作在 `datamodel` 而非本模組

使用以下方式導入：

```python
from services import conflict_checker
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
