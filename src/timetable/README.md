# F3模組 - 個人課表產生與空閒時段查詢模組

## 簡介

將學生已選課程（`Student.enrolled_courses`）及已報名活動（`Student.enrolled_activities`）轉換為**每週二維課表矩陣**，並提供依星期、節次、課程代號查詢、連續空閒時段查詢，以及每日上課節數、每週總學分與空堂數統計（依 `docs/SPEC.md` F3 規範）。

**與 `Student.enrolled_courses` 的關係**：「學生選了哪些課」的唯一事實來源是 `Student.enrolled_courses` 與 `Student.enrolled_activities`；本模組產生的課表矩陣只是由這兩組代號＋`Course.slots`＋`Activity.slots` **動態推導出來的檢視結果**，不寫回 `Student`、不另外保存。加退選（F2）或課程改時間（F10）後，重新呼叫 `build_timetable` 即可取得最新課表，不會有兩份資料不同步的問題。

時段彙整與時段排序沿用 `services.conflict_checker`，不另建一套時段處理邏輯。

**模組依賴方向**：本模組只依賴 `datamodel` 與 `services`，不得匯入 F2、F7、F10 等上層模組，以便 F7 評分（空堂數、到校天數）與 F10 重新規劃反過來重用本模組而不產生循環匯入。

**課表矩陣（`Timetable`）約定：**

> 本文件中的 `Timetable` 為 `list[list[list[str]]]` 的文件簡稱；實際程式碼為符合 `tests/common/test_spec_guardrails.py` 模組層級變數全大寫規範，於型別註記中直接使用 `list[list[list[str]]]`。

```python
# timetable[day_index][period_index] -> 佔用者代號清單（型別：list[list[list[str]]]）
```

- **維度固定 7 × 12**：列索引對應 `datamodel.DAYS`（`"1"`～`"7"`，星期一至星期日），欄索引對應 `datamodel.PERIODS`（`"123456789abc"`，共 12 節）。例如時段 `"2-a"` 對應 `timetable[1][9]`。
- **每格為佔用者代號清單**：空堂為 `[]`；一格可同時容納多個課程／活動代號，用以呈現「不同課程及活動的時段占用情況」（含重疊）。格內順序依佔用字典的插入順序（課程在前、活動在後）。
- **同一課程每週多次上課**：課程的每個 `slots` 時段都會寫入對應格子，不會只顯示第一個時段。
- **活動投影**：活動透過 `Activity.slots`（依 `date.isoweekday()` 換算星期與節次）投影至週課表；完全落在課間休息的活動不佔任何格子。

**設計約定：**

- **純函式與容器隔離**：不修改傳入的實體、集合或課表，每次呼叫皆回傳全新容器。
- **查詢結果不拋例外**：查無資料時回傳空容器（`[]`、`{}`）；只有參數不合法或跨表參照不存在才拋出例外。
- **統一時段排序**：回傳的時段一律依 `(星期, 節次)` 升冪排序，節次順序以 `datamodel.PERIODS` 為準（`"9"` 排在 `"a"` 之前）。
- **最小參數粒度**：函式只接收實際需要的資料與集合，不使用全域變數、不呼叫 `input()` / `print()`；終端機輸出由呼叫端決定。

會丟出兩種錯誤：

- `ValidationError`（時段、星期、節次格式不合法，查詢範圍顛倒，或傳入的課表不是 7 × 12 矩陣時拋出）
- `NotFoundError`（學生已選課程或已報名活動代號不存在於主集合時拋出）

錯誤的實作在`datamodel`而非本模組

使用以下方式導入：

```python
from timetable import timetable_builder, timetable_query
```

套件根層定義 `__all__ = ["timetable_builder", "timetable_query"]`，內部一律採絕對匯入（比照 `data_manager`、`services`）。

詳細的函式介紹參考以下內容

## timetable_builder.py

### 1. `build_timetable_from_occupancy`

將佔用字典轉換為 7 × 12 課表矩陣。本函式為純資料轉換，不需要學生或課程實體，可供 F7 候選課表、F10 重新規劃結果直接產生課表。

- **函式簽名**：

  ```python
  def build_timetable_from_occupancy(
      occupied: dict[str, list[str]],
  ) -> Timetable
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `occupied` | `dict[str, list[str]]` | 佔用字典，key 為課程代號或活動代號，value 為其時段清單（格式同 `services.conflict_checker.find_slot_conflicts` 的 `occupied`） |

- **回傳值**：`Timetable` — 全新的 7 × 12 課表矩陣；`occupied` 為 `{}` 時回傳全部為 `[]` 的空課表。
- **拋出例外**：
  - `ValidationError`：當 `occupied` 中任一 value 非 `list` 或包含不合法時段格式時拋出，並一次列出所有錯誤。
- **使用範例**：

  ```python
  from timetable import timetable_builder

  timetable = timetable_builder.build_timetable_from_occupancy(
      {
          "CS001": ["2-8", "2-9", "4-3"],  # 同一課程每週上課兩次
          "A01": ["2-7"],
      }
  )
  # timetable[1][7] == ["CS001"]  (星期二第 8 節)
  # timetable[3][2] == ["CS001"]  (星期四第 3 節)
  # timetable[1][6] == ["A01"]    (星期二第 7 節)
  ```

---

### 2. `build_timetable`

依學生已選課程與已報名活動產生個人週課表。內部先呼叫 `services.conflict_checker.collect_student_occupancy` 彙整佔用字典，再交由 `build_timetable_from_occupancy` 轉換。

- **函式簽名**：

  ```python
  def build_timetable(
      student: Student,
      courses: dict[str, Course],
      activities: dict[str, Activity],
  ) -> Timetable
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student` | `Student` | 欲產生課表的學生物件 |
  | `courses` | `dict[str, Course]` | 系統課程主字典（以課程代號為 key） |
  | `activities` | `dict[str, Activity]` | 系統活動主字典（以活動代號為 key） |

- **回傳值**：`Timetable` — 該學生的 7 × 12 課表矩陣（未選任何課程或活動時回傳空課表）。
- **拋出例外**：
  - `NotFoundError`：當 `student.enrolled_courses` 或 `student.enrolled_activities` 中有任何代號不存在於 `courses` 或 `activities` 時拋出（不靜默跳過）。
- **使用範例**：

  ```python
  from datamodel import load_seed_data
  from timetable import timetable_builder

  seed, _ = load_seed_data()
  student = seed.students["1150101"]
  timetable = timetable_builder.build_timetable(student, seed.courses, seed.activities)
  ```

---

### 3. `format_timetable`

將課表矩陣排版為可直接輸出至命令列的文字表格（本函式只回傳字串，不呼叫 `print()`）。列為節次 1～c，欄為星期一～日；空堂顯示 `空堂`，多個佔用者以 `/` 串接。

- **函式簽名**：

  ```python
  def format_timetable(
      timetable: Timetable,
      names: dict[str, str] | None = None,
  ) -> str
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 欲排版的課表矩陣 |
  | `names` | `dict[str, str] \| None` | 代號對應顯示名稱（例如 `{"CS001": "程式設計"}`）；未提供或查無對應時直接顯示代號（預設 `None`） |

- **回傳值**：`str` — 以換行分隔的課表文字（含表頭列）。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  names = {code: course.name for code, course in seed.courses.items()}
  names |= {aid: act.name for aid, act in seed.activities.items()}
  text = timetable_builder.format_timetable(timetable, names)
  ```

## timetable_query.py

### 1. `query_slot`

查詢單一時段的佔用者。

- **函式簽名**：

  ```python
  def query_slot(
      timetable: Timetable,
      slot: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |
  | `slot` | `str` | 時段，格式為 `"<DAYS>-<PERIODS>"`（例如 `"2-a"`） |

- **回傳值**：`list[str]` — 該時段的佔用者代號清單副本（空堂回傳 `[]`）。
- **拋出例外**：
  - `ValidationError`：當 `slot` 格式不合法或 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  from timetable import timetable_query

  timetable_query.query_slot(timetable, "2-8")
  # ["CS001"]
  ```

---

### 2. `query_by_day`

查詢指定星期所有被佔用的節次。

- **函式簽名**：

  ```python
  def query_by_day(
      timetable: Timetable,
      day: str,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |
  | `day` | `str` | 星期代號，須為 `"1"`～`"7"` 的單一字元（屬於 `datamodel.DAYS`） |

- **回傳值**：`dict[str, list[str]]` — `{節次: 佔用者代號清單}`，只含有佔用的節次，依 `PERIODS` 順序排列；該日無課回傳 `{}`。
- **拋出例外**：
  - `ValidationError`：當 `day` 非長度為 `1` 且屬於 `DAYS` 的字串，或 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  timetable_query.query_by_day(timetable, "2")
  # {"7": ["A01"], "8": ["CS001"], "9": ["CS001"]}
  ```

---

### 3. `query_by_period`

查詢指定節次在一週七天中被佔用的情況。

- **函式簽名**：

  ```python
  def query_by_period(
      timetable: Timetable,
      period: str,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |
  | `period` | `str` | 節次代號，須為屬於 `datamodel.PERIODS` 的單一字元 |

- **回傳值**：`dict[str, list[str]]` — `{星期: 佔用者代號清單}`，只含有佔用的星期，依 `DAYS` 順序排列；全週該節皆空回傳 `{}`。
- **拋出例外**：
  - `ValidationError`：當 `period` 非長度為 `1` 且屬於 `PERIODS` 的字串，或 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  timetable_query.query_by_period(timetable, "3")
  # {"4": ["CS001"]}
  ```

---

### 4. `find_slots_by_code`

查詢指定課程或活動代號在課表中佔用的所有時段；同一課程每週上課多次時會全部列出。

- **函式簽名**：

  ```python
  def find_slots_by_code(
      timetable: Timetable,
      code: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |
  | `code` | `str` | 課程代號或活動代號（去掉前後空白後不可為空） |

- **回傳值**：`list[str]` — 依 `(星期, 節次)` 排序的時段清單；代號不在課表中回傳 `[]`。
- **拋出例外**：
  - `ValidationError`：當 `code` 非 `str` 或去掉前後空白後為空字串，或 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  timetable_query.find_slots_by_code(timetable, "CS001")
  # ["2-8", "2-9", "4-3"]
  ```

---

### 5. `find_free_blocks`

在指定時間範圍內找出所有**連續空閒時段**。

> **團隊自訂規則**：範圍以 `(星期, 節次)` 線性順序從 `start_slot` 到 `end_slot`（含兩端），可跨日；但連續空堂**不跨日串接**（星期一第 c 節與星期二第 1 節不視為連續）。

- **函式簽名**：

  ```python
  def find_free_blocks(
      timetable: Timetable,
      start_slot: str,
      end_slot: str,
      min_length: int = 1,
  ) -> list[list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |
  | `start_slot` | `str` | 範圍起點時段（例如 `"1-1"`） |
  | `end_slot` | `str` | 範圍終點時段（例如 `"3-c"`），不可早於 `start_slot` |
  | `min_length` | `int` | 連續空堂的最少節數（預設 `1`，須為非 `bool` 且 `>= 1` 的整數） |

- **回傳值**：`list[list[str]]` — 每個元素為一段連續空閒時段（已排序的時段清單），各段依起始時段排序；長度小於 `min_length` 的段落不列入；範圍內完全無空堂回傳 `[]`。
- **拋出例外**：
  - `ValidationError`：當 `start_slot` / `end_slot` 格式不合法、`start_slot` 晚於 `end_slot`、`min_length` 非法，或 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  # 課表：星期二第 7～9 節、星期四第 3 節有課
  # 跨日查詢：星期二第 5 節到星期四第 4 節之間，至少連續三節的空堂
  timetable_query.find_free_blocks(timetable, "2-5", "4-4", min_length=3)
  # [
  #     ["2-a", "2-b", "2-c"],
  #     ["3-1", "3-2", "3-3", "3-4", "3-5", "3-6",
  #      "3-7", "3-8", "3-9", "3-a", "3-b", "3-c"],
  # ]
  # 「2-5、2-6」、「4-1、4-2」與「4-4」皆不足三節，不列入
  ```

---

### 6. `find_overlapping_cells`

找出課表中被兩個以上課程／活動同時佔用的時段，用於顯示時段占用衝突情況（正常經過 F2 加選檢查的課表應回傳 `{}`）。

- **函式簽名**：

  ```python
  def find_overlapping_cells(
      timetable: Timetable,
  ) -> dict[str, list[str]]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |

- **回傳值**：`dict[str, list[str]]` — `{時段: 佔用者代號清單}`，只含佔用者數量 `>= 2` 的時段，依 `(星期, 節次)` 排序；無重疊回傳 `{}`。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  timetable_query.find_overlapping_cells(timetable)
  # {}
  ```

---

### 7. `count_daily_periods`

統計每日上課（被佔用）的節數；同一格有多個佔用者時只計 1 節。

- **函式簽名**：

  ```python
  def count_daily_periods(
      timetable: Timetable,
  ) -> dict[str, int]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |

- **回傳值**：`dict[str, int]` — `{星期: 佔用節數}`，固定包含 `"1"`～`"7"` 七個 key（無課日為 `0`），依 `DAYS` 順序排列。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  timetable_query.count_daily_periods(timetable)
  # {"1": 0, "2": 3, "3": 0, "4": 1, "5": 0, "6": 0, "7": 0}
  ```

---

### 8. `count_gap_periods`

統計每日**空堂數**。

> **團隊自訂規則**：空堂為「當日第一個被佔用節次與最後一個被佔用節次之間的未佔用節數」；當日無課或只有一段連續課程時為 `0`。第一節課之前與最後一節課之後的空閒不算空堂。

- **函式簽名**：

  ```python
  def count_gap_periods(
      timetable: Timetable,
  ) -> dict[str, int]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `timetable` | `Timetable` | 課表矩陣 |

- **回傳值**：`dict[str, int]` — `{星期: 空堂數}`，固定包含 `"1"`～`"7"` 七個 key，依 `DAYS` 順序排列；每週總空堂數可由 `sum(result.values())` 取得。
- **拋出例外**：
  - `ValidationError`：當 `timetable` 不是 7 × 12 矩陣時拋出。
- **使用範例**：

  ```python
  # 星期二佔用第 2 節與第 6 節 -> 中間第 3、4、5 節為空堂
  timetable_query.count_gap_periods(timetable)
  # {"1": 0, "2": 3, "3": 0, "4": 0, "5": 0, "6": 0, "7": 0}
  ```

---

### 9. `calculate_total_credits`

計算學生已選課程的每週總學分（活動不計學分）。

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
  | `courses` | `dict[str, Course]` | 系統課程主字典（以課程代號為 key） |

- **回傳值**：`int` — `student.enrolled_courses` 中所有課程 `credits` 的總和（未選課回傳 `0`）。
- **拋出例外**：
  - `NotFoundError`：當 `student.enrolled_courses` 中有任何代號不存在於 `courses` 時拋出。
- **使用範例**：

  ```python
  total = timetable_query.calculate_total_credits(student, seed.courses)
  ```

## 組合範例

以下示範產生學生個人課表、輸出文字課表，並彙整 F3 要求的統計資訊。

```python
from datamodel import load_seed_data
from timetable import timetable_builder, timetable_query

seed, _ = load_seed_data()
student = seed.students["1150101"]

# 1. 產生課表矩陣
timetable = timetable_builder.build_timetable(student, seed.courses, seed.activities)

# 2. 排版輸出（由呼叫端決定是否 print）
names = {code: course.name for code, course in seed.courses.items()}
names |= {aid: act.name for aid, act in seed.activities.items()}
print(timetable_builder.format_timetable(timetable, names))

# 3. 統計資訊
daily = timetable_query.count_daily_periods(timetable)
gaps = timetable_query.count_gap_periods(timetable)
credits = timetable_query.calculate_total_credits(student, seed.courses)

# 4. 查詢星期一第 1 節到星期五第 9 節之間至少連續兩節的空堂
# 注意：範圍為線性區間，星期一～四的第 a～c 節也會落在 "1-1"～"5-9" 之間，
# 若只要白天時段，需再依節次過濾
free_blocks = timetable_query.find_free_blocks(timetable, "1-1", "5-9", min_length=2)
```

### 輸出結果範例

```text
========== 個人課表 ==========
學號：1150101
節次  一        二        三        四        五        六    日
1     空堂      空堂      空堂      空堂      空堂      空堂  空堂
2     空堂      微積分    空堂      空堂      空堂      空堂  空堂
3     空堂      空堂      空堂      程式設計  空堂      空堂  空堂
...
==============================
每日上課節數：一 0｜二 4｜三 0｜四 1｜五 0｜六 0｜日 0
每週總學分：18
空堂數：二 3（合計 3）
連續空閒時段：
  星期一 第 1～9 節
  星期二 第 3～5 節
```

> 上述數值僅為排版示意，實際內容依模擬資料而定。

## 驗收條件對應

依 `docs/SPEC.md` F3 驗收條件，自動化測試至少涵蓋以下情境（測試目錄 `tests/timetable/`）：

| 驗收條件 | 對應函式 | 測試重點 |
| :--- | :--- | :--- |
| 星期一至星期日 × 12 節課表矩陣 | `build_timetable_from_occupancy`、`build_timetable` | 回傳矩陣為 7 × 12；`"x-a"`～`"x-c"` 對應索引 9～11 |
| 同一課程每週上課多次 | `build_timetable_from_occupancy`、`find_slots_by_code` | 所有 `slots` 皆寫入對應格子並能完整查回 |
| 同一天多門課程 | `query_by_day`、`count_daily_periods` | 同日多門課依節次排序、節數正確 |
| 連續三節空堂 | `find_free_blocks`、`count_gap_periods` | `min_length=3` 剛好命中三節、兩節不命中；空堂數計算正確 |
| 跨日查詢 | `find_free_blocks` | 範圍跨越多天時正確切段、不跨日串接；起點晚於終點拋出 `ValidationError` |
| 課程與活動占用情況 | `build_timetable`、`find_overlapping_cells` | 活動依 `Activity.slots` 投影；重疊格正確列出所有佔用者 |
| 跨表參照錯誤 | `build_timetable`、`calculate_total_credits` | 已選代號不存在時拋出 `NotFoundError` |

## 待擴充

- **活動跨週問題**：活動具有實際日期，目前僅依星期投影至週課表；若後續需要「指定週次」課表，需新增週次參數並篩選 `Activity.date`。
- **結構化課表模型**：目前課表以 `list[list[list[str]]]` 表示；若後續導入結構化資料模型（例如 `Timetable` dataclass），相關規格追蹤於 Issue [#6](https://github.com/wayne0208/Programming-Repository/issues/6)。
