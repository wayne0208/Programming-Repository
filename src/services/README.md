# services模組 - 各種抽象服務的模組

## 簡介

> **狀態**：規劃中，尚未實作，介面以本文件為準。

本模組提供跨功能共用、與具體 F 模組無關的純服務函式。第一個服務 `conflict_checker` 為 F2、F3、F4、F7、F10 共用的「時段衝突檢查機制」（依 `docs/SPEC.md` F4 規範：「教室配置須與課程資料共用同一套時段衝突檢查機制」）。

**設計約定：**

- **純函式與容器隔離**：不修改傳入的集合或實體，每次呼叫皆回傳全新容器（`list` 或 `dict`）。
- **一次檢查全部衝突**：不因發現第一筆衝突就提前中止，一律掃描所有佔用對象並完整回報。
- **統一時段排序**：回傳的時段清單一律依 `(星期, 節次)` 升冪排序，節次順序以 `datamodel.PERIODS`（`"123456789abc"`）為準（例如 `"2-9"` 排在 `"2-a"` 之前）。
- **最小參數粒度**：函式只接收實際需要的資料與集合，不使用全域變數。

會丟出兩種錯誤：

- `ValidationError`（時段格式或參數不合法時拋出）
- `NotFoundError`（學生已選課程或已報名活動代號不存在於主集合時拋出）

錯誤的實作在 `datamodel` 而非本模組。

使用以下方式導入：

```python
from services import conflict_checker
```

套件根層定義 `__all__ = ["conflict_checker"]`，內部一律採絕對匯入（比照 `data_manager`）。

詳細的函式介紹參考以下內容。

## conflict_checker.py

### 1. `sort_slots`

驗證時段清單中的每一筆時段格式，並依 `(星期, 節次)` 順序由早到晚排序後回傳全新清單。節次順序依 `datamodel.PERIODS`（`"123456789abc"`），確保 `"a"`、`"b"`、`"c"` 排在 `"9"` 之後。

- **函式簽名**：

  ```python
  def sort_slots(
      slots: list[str],
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `slots` | `list[str]` | 欲驗證與排序的時段清單，每筆須為長度 3 且符合 `"<DAYS>-<PERIODS>"` 格式的字串 |

- **回傳值**：`list[str]` — 依 `(星期, 節次)` 排序後的全新時段清單（不修改原 `slots`）。
- **拋出例外**：
  - `ValidationError`：當 `slots` 非 `list` 或其中包含不合法的時段格式時拋出，並一次列出所有格式錯誤。
- **使用範例**：

  ```python
  from services import conflict_checker

  ordered = conflict_checker.sort_slots(["2-a", "1-3", "2-9"])
  # ["1-3", "2-9", "2-a"]
  ```

---

### 2. `find_overlapping_slots`

比對兩組時段清單，回傳兩者的交集時段（去除重複並依 `(星期, 節次)` 排序）。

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

- **回傳值**：`list[str]` — 兩組時段的交集（去重且已排序）；若無重疊則回傳 `[]`。
- **拋出例外**：
  - `ValidationError`：當 `slots_a` 或 `slots_b` 非 `list`，或任一時段格式不合法時拋出。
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

判斷兩組時段清單是否存在任何重疊時段，行為等同於 `len(find_overlapping_slots(slots_a, slots_b)) > 0`。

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

- **回傳值**：`bool` — 若存在至少一個重疊時段回傳 `True`，否則回傳 `False`。
- **拋出例外**：
  - `ValidationError`：當 `slots_a` 或 `slots_b` 非 `list`，或任一時段格式不合法時拋出。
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

將目標時段清單與所有佔用者的時段清單逐一比對，回傳發生衝堂的佔用者及其排序後的重疊時段。本函式為 F2 學生衝堂檢查、F4 教室衝堂檢查與 F7 課表搜尋剪枝共用的核心函式；會檢查**所有**佔用者而不提前中止。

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
  | `occupied` | `dict[str, list[str]]` | 已佔用時段字典，key 為佔用者 ID（課程代號或活動代號），value 為其時段清單 |

- **回傳值**：`dict[str, list[str]]` — 僅包含有重疊的項目 `{佔用者ID: 排序後的重疊時段}`，保留 `occupied` 原有的插入順序；若完全無衝突則回傳 `{}`。
- **拋出例外**：
  - `ValidationError`：當 `target_slots` 或 `occupied` 中任一 value 非 `list` 或包含不合法時段格式時拋出。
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

彙整單一學生目前已選課程與已報名活動的時段，組裝為可供 `find_slot_conflicts` 使用的 `occupied` 字典。課程依 `student.enrolled_courses` 順序置於前段（取 `course.slots`），活動依 `student.enrolled_activities` 順序置於後段（取 `activity.slots`）。

> **前提約定**：課程代號與活動代號屬於不同命名空間（例如模擬資料中分別為 `CS0xx` 與 `Axx`），不會互相覆蓋鍵值。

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

- **回傳值**：`dict[str, list[str]]` — 以課程代號／活動代號為 key、對應時段清單副本為 value 的佔用字典（課程在前、活動在後）。
- **拋出例外**：
  - `NotFoundError`：當 `student.enrolled_courses` 或 `student.enrolled_activities` 中有任何代號不存在於 `courses` 或 `activities` 時拋出（不靜默跳過，確保跨表參照錯誤能明確浮現）。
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

收集指定教室目前已被課程與活動佔用的所有時段，組裝為 `occupied` 字典。課程依 `courses` 插入順序置於前段（篩選 `course.room == room`），活動依 `activities` 插入順序置於後段（篩選 `activity.room == room`，`room is None` 的活動略過），並排除 `exclude_ids` 中指定的代號（例如修改既有課程或活動時排除自身）。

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

- **回傳值**：`dict[str, list[str]]` — 該教室的時段佔用字典（課程在前、活動在後，各自保留原字典插入順序）。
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

直接比對兩項活動的日期與起訖時間，判斷兩者是否發生時間重疊。依 `datamodel` 約定，「活動 vs. 活動」直接比較 `date`、`start_time`、`end_time`，不透過 `Activity.slots` 節次比對。當兩項活動為同一天（`a.date == b.date`）且開區間重疊（`max(a.start_time, b.start_time) < min(a.end_time, b.end_time)`）時回傳 `True`；時間端點剛好相接（如 `09:00` 結束與 `09:00` 開始）不算重疊。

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

- **回傳值**：`bool` — 兩項活動時間重疊時回傳 `True`，否則回傳 `False`。
- **拋出例外**：無（`Activity` 實體於建構時已完成日期與起訖時間合法性驗證）。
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

## 組合範例

以下示範 F2 加選檢查如何組合 `conflict_checker` 的函式，同時檢查**學生衝堂**與**教室衝堂**，並將兩側衝突合併後依各筆第一個重疊時段排序。

> 學分上限與修課人數上限檢查由 F2 模組自行負責，不在本服務範圍內。

```python
from datamodel import load_seed_data
from services import conflict_checker

seed, _ = load_seed_data()
student = seed.students["1150101"]
new_course = seed.courses["CS002"]  # 日文，時段 ["2-7", "2-8"]，教室 "03303"
activity = seed.activities["A01"]   # 範例參考：slots 為 ["2-7"]

# 1. 學生衝堂檢查（已選課程 + 已報名活動）
student_occupied = conflict_checker.collect_student_occupancy(
    student, seed.courses, seed.activities
)
student_conflicts = conflict_checker.find_slot_conflicts(
    new_course.slots, student_occupied
)

# 2. 教室衝堂檢查（排除目標課程自身）
room_occupied = conflict_checker.collect_room_occupancy(
    new_course.room,
    seed.courses,
    seed.activities,
    exclude_ids={new_course.code},
)
room_conflicts = conflict_checker.find_slot_conflicts(
    new_course.slots, room_occupied
)

# 3. 合併兩側衝突並依每筆第一個重疊時段排序
all_conflicts = list(student_conflicts.items()) + list(room_conflicts.items())
sorted_conflicts = sorted(
    all_conflicts,
    key=lambda item: conflict_checker.sort_slots([item[1][0]])[0],
)
```

## 待擴充

- **後續服務模組**：未來新增共用的抽象服務（例如 F9 校園路徑規劃、F7 課表評分服務）時，須將子模組加入 `services/__init__.py` 的 `__all__`，並比照本文件格式補上函式簽名、參數表、回傳值、例外與使用範例。
- **結構化衝突模型**：目前衝突結果暫以 `dict[str, list[str]]` 表示；後續若導入結構化 `Conflict` 資料模型，相關規格與實作追蹤於 Issue [#6](https://github.com/wayne0208/Programming-Repository/issues/6)。
