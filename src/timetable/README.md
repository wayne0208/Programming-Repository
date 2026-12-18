# F3模組 - 個人課表產生與空閒時段查詢模組

## 簡介

將學生已選課程與已報名活動，或時段佔用字典轉換為每週 7 × 12 二維課表矩陣（`list[list[list[str]]]`，列索引 `0`～`6` 對應 `datamodel.DAYS`、欄索引 `0`～`11` 對應 `datamodel.PERIODS`，每格為佔用者代號清單、空堂為 `[]`），並提供查詢、連續空閒時段搜尋、統計與文字排版函式。

會丟出兩種錯誤：

- `ValidationError`（時段、星期、節次格式不合法，查詢範圍顛倒，或課表不是 7 × 12 矩陣時拋出）
- `NotFoundError`（學生已選課程或已報名活動代號不存在於主集合時拋出）

錯誤的實作在 `datamodel` 而非本模組

使用以下方式導入：

```python
from timetable import timetable_builder, timetable_query
```

詳細的函式介紹參考以下內容

## timetable_builder.py

### 1. `build_timetable_from_occupancy`

將佔用字典轉換為全新的 7 × 12 課表矩陣，保留各佔用者插入順序並於同一格內去重。

- **函式簽名**：

  ```python
  def build_timetable_from_occupancy(
      occupied: dict[str, list[str]],
  ) -> list[list[list[str]]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `occupied` | `dict[str, list[str]]` | 佔用字典，key 為非空字串代號，value 為時段清單（`"<DAYS>-<PERIODS>"`） |

- **回傳值**：`list[list[list[str]]]` — 7 × 12 課表矩陣；`occupied` 為 `{}` 時回傳全部為 `[]` 的空課表。
- **拋出例外**：
  - `ValidationError`：當 `occupied` 非 `dict`、key 非非空字串，或任一時段格式不合法時拋出（一次收集全部錯誤）。
- **使用範例**：

  ```python
  from timetable import timetable_builder

  timetable = timetable_builder.build_timetable_from_occupancy(
      {
          "CS001": ["2-8", "2-9", "4-3"],
          "A01": ["2-7"],
      }
  )
  # timetable[1][7] == ["CS001"]
  ```

---

### 2. `build_timetable`

依學生的 `enrolled_courses` 與 `enrolled_activities` 產生個人 7 × 12 課表矩陣（課程在前、活動在後）。

- **函式簽名**：

  ```python
  def build_timetable(
      student: Student,
      courses: dict[str, Course],
      activities: dict[str, Activity],
  ) -> list[list[list[str]]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student` | `Student` | 欲產生課表的學生物件 |
  | `courses` | `dict[str, Course]` | 課程字典（以課程代號為 key） |
  | `activities` | `dict[str, Activity]` | 活動字典（以活動代號為 key） |

- **回傳值**：`list[list[list[str]]]` — 該學生的 7 × 12 課表矩陣。
- **拋出例外**：
  - `NotFoundError`：當學生已選課程或已報名活動代號不存在於 `courses` 或 `activities` 時拋出。
- **使用範例**：

  ```python
  from datamodel import load_seed_data
  from timetable import timetable_builder

  seed, _ = load_seed_data()
  timetable = timetable_builder.build_timetable(
      seed.students["1150101"],
      seed.courses,
      seed.activities,
  )
  ```

---

### 3. `format_timetable`

將 7 × 12 課表矩陣排版為以 tab 分隔的文字表格（列為節次 `1`～`c`，欄為星期一～日；空堂顯示 `空堂`，多個佔用者以 `/` 串接）。

- **函式簽名**：

  ```python
  def format_timetable(
      timetable: list[list[list[str]]],
      names: dict[str, str] | None = None,
  ) -> str
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `names` | `dict[str, str] \| None` | 代號對應顯示名稱；未提供或查無對應時顯示原代號（預設 `None`） |

- **回傳值**：`str` — 含表頭與 12 列節次的課表文字。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣，或 `names` 非 `dict`（且非 `None`）時拋出。
- **使用範例**：

  ```python
  names = {code: course.name for code, course in seed.courses.items()}
  names |= {aid: act.name for aid, act in seed.activities.items()}
  text = timetable_builder.format_timetable(timetable, names)
  ```

## timetable_query.py

### 1. `query_slot`

查詢單一時段的佔用者代號清單。

- **函式簽名**：

  ```python
  def query_slot(
      timetable: list[list[list[str]]],
      slot: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `slot` | `str` | 時段字串（`"<DAYS>-<PERIODS>"`，例如 `"2-a"`） |

- **回傳值**：`list[str]` — 該時段的佔用者代號清單副本（空堂回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣或 `slot` 格式不合法時拋出。
- **使用範例**：

  ```python
  from timetable import timetable_query

  occupants = timetable_query.query_slot(timetable, "2-8")
  ```

---

### 2. `query_by_day`

查詢指定星期所有被佔用的節次。

- **函式簽名**：

  ```python
  def query_by_day(
      timetable: list[list[list[str]]],
      day: str,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `day` | `str` | 星期代號，須為 `"1"`～`"7"` 的單一字元（屬於 `datamodel.DAYS`） |

- **回傳值**：`dict[str, list[str]]` — `{節次: 佔用者代號清單}`，依 `PERIODS` 順序排列（該日無課回傳 `{}`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣或 `day` 非法時拋出。
- **使用範例**：

  ```python
  tuesday = timetable_query.query_by_day(timetable, "2")
  ```

---

### 3. `query_by_period`

查詢指定節次在一週七天中被佔用的星期與代號。

- **函式簽名**：

  ```python
  def query_by_period(
      timetable: list[list[list[str]]],
      period: str,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `period` | `str` | 節次代號，須為屬於 `datamodel.PERIODS` 的單一字元 |

- **回傳值**：`dict[str, list[str]]` — `{星期: 佔用者代號清單}`，依 `DAYS` 順序排列（全週該節皆空回傳 `{}`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣或 `period` 非法時拋出。
- **使用範例**：

  ```python
  period_3 = timetable_query.query_by_period(timetable, "3")
  ```

---

### 4. `find_slots_by_code`

查詢指定課程或活動代號在課表中出現的所有時段。

- **函式簽名**：

  ```python
  def find_slots_by_code(
      timetable: list[list[list[str]]],
      code: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `code` | `str` | 課程代號或活動代號（去掉前後空白後不可為空） |

- **回傳值**：`list[str]` — 依 `(星期, 節次)` 排序的時段清單（未出現回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣或 `code` 非非空字串時拋出。
- **使用範例**：

  ```python
  slots = timetable_query.find_slots_by_code(timetable, "CS001")
  ```

---

### 5. `find_free_blocks`

在 `start_slot` 到 `end_slot`（含兩端）範圍內找出所有連續空閒時段；可跨日查詢，但連續空堂不會跨日串接（`day-c` 與隔日 `1` 分開計算）。

- **函式簽名**：

  ```python
  def find_free_blocks(
      timetable: list[list[list[str]]],
      start_slot: str,
      end_slot: str,
      min_length: int = 1,
  ) -> list[list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |
  | `start_slot` | `str` | 範圍起點時段（例如 `"1-1"`） |
  | `end_slot` | `str` | 範圍終點時段（例如 `"3-c"`），不可早於 `start_slot` |
  | `min_length` | `int` | 連續空堂最少節數（預設 `1`，須為非 `bool` 且 `>= 1` 的整數） |

- **回傳值**：`list[list[str]]` — 符合長度門檻的連續空閒時段清單，依起始時段排序（無符合者回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣、`start_slot`/`end_slot` 格式不合法、`start_slot` 晚於 `end_slot` 或 `min_length` 非法時拋出。
- **使用範例**：

  ```python
  blocks = timetable_query.find_free_blocks(timetable, "2-5", "4-4", min_length=3)
  ```

---

### 6. `find_overlapping_cells`

找出課表中被兩個以上課程或活動同時佔用的時段。

- **函式簽名**：

  ```python
  def find_overlapping_cells(
      timetable: list[list[list[str]]],
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |

- **回傳值**：`dict[str, list[str]]` — `{時段: 佔用者代號清單}`，依 `(星期, 節次)` 排序（無重疊回傳 `{}`）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  overlaps = timetable_query.find_overlapping_cells(timetable)
  ```

---

### 7. `count_daily_periods`

統計每日有課（被佔用）的節數，同一格有多個佔用者時只計 1 節。

- **函式簽名**：

  ```python
  def count_daily_periods(
      timetable: list[list[list[str]]],
  ) -> dict[str, int]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |

- **回傳值**：`dict[str, int]` — `{星期: 佔用節數}`，固定包含 `"1"`～`"7"` 七個 key。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  daily_counts = timetable_query.count_daily_periods(timetable)
  ```

---

### 8. `count_gap_periods`

統計每日空堂數（當日第一個與最後一個被佔用節次之間的未佔用節數；無課或僅一節有課時為 `0`）。

- **函式簽名**：

  ```python
  def count_gap_periods(
      timetable: list[list[list[str]]],
  ) -> dict[str, int]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `list[list[list[str]]]` | 7 × 12 課表矩陣 |

- **回傳值**：`dict[str, int]` — `{星期: 空堂數}`，固定包含 `"1"`～`"7"` 七個 key。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  gap_counts = timetable_query.count_gap_periods(timetable)
  ```

---

### 9. `calculate_total_credits`

計算學生已選課程的每週總學分（不計活動）。

- **函式簽名**：

  ```python
  def calculate_total_credits(
      student: Student,
      courses: dict[str, Course],
  ) -> int
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student` | `Student` | 欲計算學分的學生物件 |
  | `courses` | `dict[str, Course]` | 課程字典（以課程代號為 key） |

- **回傳值**：`int` — 已選課程的 `credits` 總和（未選課回傳 `0`）。
- **拋出例外**：
  - `NotFoundError`：當 `student.enrolled_courses` 中有任何代號不存在於 `courses` 時拋出。
- **使用範例**：

  ```python
  total = timetable_query.calculate_total_credits(student, seed.courses)
  ```
