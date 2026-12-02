# F1 課程與學生資料管理模組（data_manager）規格

> **狀態**：已實作（初版對應 commit `2a28ede`；契約修訂於 `refactor/data-manager-contracts`）  
> **現行使用文件**：[src/data_manager/README.md](../../src/data_manager/README.md)  

## Problem Statement

目前系統已完成基礎資料模型層（`datamodel`），提供具欄位自我驗證能力的 `Course`、`Student` 實體與統一例外階層，但負責 F1「課程與學生資料管理」的 `data_manager` 套件尚未完整：

1. **缺乏學生資料管理介面**：僅完成課程端五項基礎增刪改查操作，尚未提供對稱的學生端建立、新增、依學號查詢、整筆替換與刪除介面。
2. **課程條件查詢尚未齊備**：目前僅支援依課程代號單筆查詢，尚未涵蓋 F1 規格要求的依授課教師、上課星期、必選修類別及剩餘名額查詢能力。
3. **套件根層公開介面未定義**：套件根層尚未匯出 `course_manager` 與 `student_manager` 子模組，外部模組無法依文件約定的統一入口匯入。
4. **模組文件與測試接縫待補齊**：學生管理與課程條件查詢的使用說明尚未寫入模組文件，既有範例存在舊版時段字串格式，且測試目錄命名與單一公開測試接縫尚待對齊。

## Solution

在既有 `datamodel` 之上補齊 `data_manager` 套件，專注完成 F1 課程與學生資料管理核心功能：

1. **對稱的學生管理子模組（`student_manager`）**：比照 `course_manager` 的設計契約，提供 `create_student`、`add_student`、`find_student_by_id`、`replace_student` 與 `delete_student` 五個純資料集合操作函式，並於課程與學生兩端統一採用「不可變主鍵就地替換」（2 參數 `replace_*`）契約。
2. **回傳主鍵清單的課程條件查詢（`course_manager`）**：將 `replace_course` 調整為 2 參數不可變主鍵替換（其餘四個課程基礎操作維持不變），並提供 `find_courses_by_teacher`、`find_courses_by_day`、`find_courses_by_category` 與 `find_courses_by_remaining_seats` 四個獨立查詢函式；統一接收 `course_list: dict[str, Course]` 並回傳依 `course_list` 插入順序排列的課程代號清單 `list[str]`（查無結果回傳空串列 `[]`，每次呼叫皆回傳全新 `list[str]`，傳入非法查詢參數則拋出 `ValidationError`）。藉此強制單一事實來源（Single Source of Truth）的 ID 傳遞，避免呼叫端持有過時（stale）的 `Course` 實體參照；多條件複合篩選可透過保序代號交集（如 `[c for c in r1 if c in set(r2)]`）達成，需要完整實體時再透過 `find_course_by_code` 或 `courses[code]` 向主字典查詢最新物件。
3. **單一公開套件入口與合規匯入**：於 `data_manager` 套件根層以絕對匯入公開 `course_manager` 與 `student_manager`，確保同時符合外部匯入體驗與專案單檔匯入防護檢查。
4. **TDD 漸進驗證與文件同步**：以套件根層公開介面為單一測試接縫，採 TDD 流程補齊自動化測試與測試工廠，並同步更新模組說明文件。

## User Stories

1. As a 後續功能模組開發者（F2～F10）, I want 透過 `from data_manager import course_manager, student_manager` 統一匯入課程與學生管理子模組, so that 跨模組呼叫有一致且符合靜態防護規則的公開入口。
2. As a 學生管理呼叫端, I want 呼叫 `create_student` 並明確傳入全部六個學生欄位以建立 `Student` 實體, so that 任何缺漏或格式不合法的欄位（含誤傳 `None`）皆由底層資料模型一致攔截並拋出 `ValidationError`。
3. As a 學生管理呼叫端, I want 呼叫 `add_student` 將學生加入以學號為鍵的學生字典, so that 新學生可被 $O(1)$ 索引存取。
4. As a 學生管理呼叫端, I want 在 `add_student` 遇到重複學號時收到 `DuplicateIdError` 且原學生字典保持不變, so that 既有學生資料不會被意外覆蓋。
5. As a 學生管理呼叫端, I want 呼叫 `find_student_by_id` 依學號取得對應的 `Student` 物件，並在學號不存在時收到 `NotFoundError`, so that 單筆主鍵查詢能明確區分找到實體與查無對象。
6. As a 學生管理呼叫端, I want 呼叫 2 參數的 `replace_student(student_list, new_student)` 依 `new_student.student_id` 就地覆寫既有學生資料且禁止變更主鍵, so that 學生主鍵維持不可變性（若需變更學號須顯式執行 `delete_student` + `add_student`），避免留下跨實體懸空參照並確保刪除檢核不被繞過。
7. As a 學生管理呼叫端, I want `replace_student` 在 `new_student.student_id` 不存在於 `student_list` 時拋出 `NotFoundError` 且完全不更動原字典, so that 替換介面不會暗中新增學生，且更新失敗時系統狀態維持原子性。
8. As a 學生管理呼叫端, I want 呼叫 `delete_student` 依學號移除學生，並在學號不存在或重複刪除時收到 `NotFoundError`, so that 刪除操作的成功與異常行為明確可預期。
9. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_teacher` 依授課教師姓名精確篩選課程並取得符合條件的課程代號清單 `list[str]`, so that 我能快速列出特定教師開設的所有課程代號並維持單一事實來源的 ID 傳遞。
10. As a 課程查詢呼叫端, I want 在傳入空白或非字串的教師參數給 `find_courses_by_teacher` 時收到 `ValidationError`, so that 錯誤的查詢輸入不會被靜默當成查無資料。
11. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_day` 傳入合法星期字元（`"1"`～`"7"`），找出上課時段包含該星期的所有課程代號 `list[str]`, so that 每週多次上課的課程只要任一時段落在該星期即能被正確檢出。
12. As a 課程查詢呼叫端, I want 在傳入非單一合法星期字元（例如 `"8"`、`"12"`、`"Mon"` 或空字串）給 `find_courses_by_day` 時收到 `ValidationError`, so that 呼叫端誤用星期格式時能立即被發現。
13. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_category` 依領域常數允許的必選修類別（`"必修"`、`"選修"`）篩選課程代號，並在傳入未知類別時收到 `ValidationError`, so that 課程類別查詢與資料模型的領域詞彙保持一致。
14. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_remaining_seats` 篩選剩餘名額（`capacity - enrolled`）大於等於指定門檻的課程代號，且未傳入門檻時預設為 `1`, so that 不帶額外參數即可直接查出所有尚未額滿的可選課程代號，同時也能指定更高名額門檻（含 `0`）。
15. As a 課程查詢呼叫端, I want 在傳入負數、非整數或布林值（如 `True` / `False`）作為 `min_seats` 時收到 `ValidationError`, so that Python 中 `bool` 繼承 `int` 的陷阱與無效門檻不會產生錯誤篩選結果。
16. As a 課程查詢呼叫端, I want 四個課程條件查詢函式皆接收 `course_list: dict[str, Course]` 並統一回傳 `list[str]`（符合條件的課程代號清單）, so that 我能透過保序代號交集（例如 `[c for c in r1 if c in set(r2)]`）達成多條件篩選，並一律經由 `find_course_by_code` 或 `courses[code]` 讀取最新 `Course` 實體，避免持有過時參照。
17. As a 課程查詢呼叫端, I want 四個課程條件查詢在沒有符合條件的課程時回傳空串列 `[]` 而非拋出 `NotFoundError`, so that 一般條件篩選與主鍵單筆查詢遵循 ADR-0001「業務查詢回傳空集合、操作目標缺失才拋例外」的分工原則。
18. As a 課程查詢呼叫端, I want 四個課程條件查詢每次皆回傳全新的 `list[str]` 容器並保留 `course_list` 原有插入順序, so that 對查詢結果串列進行增刪不會污染其他查詢結果或原始課程集合，且輸出順序穩定可預期。
19. As a 課程管理維護者, I want 讓 `course_manager` 五個基礎操作（`create_course`、`add_course`、`find_course_by_code`、`replace_course`、`delete_course`）維持純資料管理邊界（不在 F1 強制綁定退選防呆或跨實體參照檢查），並透過 2 參數 `replace_course(course_list, new_course)` 強制課程代號不可變, so that F1 維持單一職責與最小參數粒度，同時避免以替換介面改號造成 `Student.enrolled_courses` 懸空參照或繞過後續刪除檢查。
20. As a 團隊成員與程式碼檢視者, I want 模組說明文件完整記載 `course_manager` 與 `student_manager` 的所有公開函式簽章、參數、回傳值、例外與可直接執行的合法範例, so that 其他成員在跨模組整合與 Code Review 時能直接依文件使用。

## Implementation Decisions

### 1. 套件範圍與公開匯出契約

- `data_manager` 僅聚焦於 F1 課程與學生資料管理，包含兩個業務子模組：`course_manager` 與 `student_manager`，不納入教室管理或互動式命令列選單。
- 套件根層定義 `__all__ = ["course_manager", "student_manager"]`，僅匯出這兩個子模組，不在套件根層重複匯出各別函式。
- 依循 ADR-0001 的實作規範，套件內部一律採用絕對匯入（從 `data_manager` 與 `datamodel` 匯入所需模組、實體、常數與例外），確保單檔動態載入檢查不會因相對匯入無父套件而失敗，且不定義任何可變模組層級全域變數。

### 2. `student_manager` 基礎 CRUD 介面契約

沿用 `course_manager` 的函式命名、錯誤處理模式與不可變主鍵替換契約，對稱提供五個函式：

```python
def create_student(
    student_id: str,
    name: str,
    department: str,
    credit_limit: int,
    enrolled_courses: list[str],
    enrolled_activities: list[str],
) -> Student: ...

def add_student(student_list: dict[str, Student], student: Student) -> None: ...
def find_student_by_id(student_list: dict[str, Student], student_id: str) -> Student: ...
def replace_student(student_list: dict[str, Student], new_student: Student) -> None: ...
def delete_student(student_list: dict[str, Student], student_id: str) -> None: ...
```

- `create_student`：明確要求全部六個參數，不提供預設值，直接委派 `Student(...)` 建構與欄位驗證；任何欄位錯誤皆由 `Student` 拋出 `ValidationError`。
- `add_student`：若 `student.student_id` 已存在於 `student_list`，拋出 `DuplicateIdError` 且不覆寫既有紀錄；否則以 `student.student_id` 為鍵就地寫入。
- `find_student_by_id`：若 `student_id` 不存在於 `student_list`，拋出 `NotFoundError`；否則回傳該 `Student` 實體。
- `replace_student`：僅接收 `student_list` 與 `new_student` 兩個參數並強制不可變主鍵（`student_id`）。檢查 `new_student.student_id` 是否存在於 `student_list`（不存在則拋出 `NotFoundError` 且原字典保持不變）；存在則以 `student_list[new_student.student_id] = new_student` 就地覆寫。不支援以 `replace_student` 更改學號，亦不拋出 `DuplicateIdError`；若需變更主鍵須顯式執行 `delete_student` + `add_student`，以避免留下跨實體懸空參照及繞過刪除檢核。
- `delete_student`：若 `student_id` 不存在於 `student_list`，拋出 `NotFoundError`；否則將該鍵自字典移除。

### 3. `course_manager` 不可變主鍵替換與條件查詢契約

調整 `replace_course` 為 2 參數不可變主鍵就地替換（其餘四個課程 CRUD 函式行為維持不變），並提供四個回傳課程代號清單的條件查詢函式：

```python
def replace_course(course_list: dict[str, Course], new_course: Course) -> None: ...

def find_courses_by_teacher(course_list: dict[str, Course], teacher: str) -> list[str]: ...
def find_courses_by_day(course_list: dict[str, Course], day: str) -> list[str]: ...
def find_courses_by_category(course_list: dict[str, Course], category: str) -> list[str]: ...
def find_courses_by_remaining_seats(course_list: dict[str, Course], min_seats: int = 1) -> list[str]: ...
```

- **不可變主鍵替換契約（`replace_course`）**：僅接收 `course_list` 與 `new_course` 兩個參數並強制課程主鍵 `code` 不可變。檢查 `new_course.code` 是否存在於 `course_list`（不存在則拋出 `NotFoundError` 且不更動原字典）；存在則就地覆寫 `course_list[new_course.code] = new_course`，不再拋出 `DuplicateIdError`。若需變更課程代號，須顯式呼叫 `delete_course` + `add_course`，以避免 `Student.enrolled_courses` 出現懸空課號參照（dangling references）並防止透過改號繞過課程刪除防呆檢核。
- **共通回傳契約（四個條件查詢函式）**：四個函式皆依 `course_list` 插入迭代順序篩選並回傳全新的 `list[str]`（元素為符合條件的 `course.code`）；每次呼叫皆回傳獨立的新串列；當無任何課程符合條件時回傳空串列 `[]`，不拋出 `NotFoundError`。
- **回傳 `list[str]` 與多條件組合設計理由**：
  - 強制單一事實來源（Single Source of Truth）的 ID 傳遞，避免呼叫端保留或傳遞過時（stale）的 `Course` 實體參照。
  - 多條件複合篩選透過保序代號交集達成（例如 `[c for c in r1 if c in set(r2)]`），在維持 $O(N)$ 複雜度的同時保留 `course_list` 原始順序；需存取最新課程明細時，一律透過 `find_course_by_code(courses, code)` 或 `courses[code]` 向主字典查詢。
- **查詢參數驗證與比對規則**（參數不合法時一律拋出 `datamodel.ValidationError`）：
  - `find_courses_by_teacher`：`teacher` 須為去掉前後空白後非空的 `str`；以 `course.teacher == teacher` 進行精確比對。
  - `find_courses_by_day`：`day` 須為 `str`、長度為 `1` 且屬於 `datamodel.DAYS`（避免如 `"12"` 因字串子序列檢查誤判通過）；只要 `course.slots` 中任一時段滿足星期碼等於 `day`（即 `slot[0] == day`）即納入結果。
  - `find_courses_by_category`：`category` 須為 `str` 且屬於 `datamodel.COURSE_CATEGORIES`（`"必修"` 或 `"選修"`）；以 `course.category == category` 精確比對。
  - `find_courses_by_remaining_seats`：`min_seats` 預設為 `1`，須為非 `bool` 的 `int` 且 `min_seats >= 0`；滿足 `course.capacity - course.enrolled >= min_seats` 的課程即納入結果。

### 4. 業務驗證邊界決策

- 單筆欄位型別與格式合法性完全交由 `datamodel` 實體建構子把關。
- `data_manager` 僅負責集合鍵值存在性／唯一性檢查（`add_*` 重複主鍵拋出 `DuplicateIdError`；`find_*_by_id`／`find_*_by_code`、`replace_*`、`delete_*` 查無主鍵拋出 `NotFoundError`，且因 `replace_*` 採不可變主鍵契約，不再拋出 `DuplicateIdError`）與上述四個查詢函式的查詢參數合法性檢查（`ValidationError`）。
- 不在 `data_manager` 執行 `enrolled <= capacity`、退選／課程取消刪除防呆或跨實體參照完整性檢查（如教室代碼是否存在、學生已選課號是否存在），維持各函式僅接收單一實體字典的最小參數粒度；同時藉由禁止 `replace_*` 原地變更主鍵，避免於 F1 層面產生 `Student.enrolled_courses` 懸空參照或繞過刪除檢核。

### 5. 文件同步決策

- 同步更新套件說明文件（`src/data_manager/README.md`）：反映 2 參數不可變主鍵替換的 `replace_course` 與 `replace_student`（移除 3 參數簽章與 `DuplicateIdError` 說明，改註 `delete_*` + `add_*` 改號流程）、反映四個課程條件查詢函式回傳 `list[str]`（包含空串列 `[]` 回傳、保序代號交集組合範例與 `find_course_by_code`／`courses[code]` 取值方式），並保留 `ValidationError` 驗證規格與合法 `"<星期>-<節次>"` 時段範例。

## Testing Decisions

- **什麼是好的測試**：測試僅驗證外部可觀察行為（回傳實體或課程代號清單 `list[str]`、原集合就地異動或失敗時保持不變、回傳全新 `list[str]` 容器的隔離性、拋出的公開例外型別），不依賴或斷言任何模組內部私有輔助函式。
- **單一測試接縫（Single Testing Seam）**：全數功能測試統一透過套件根層公開介面 `from data_manager import course_manager, student_manager` 呼叫，確保套件匯出契約與子模組行為在同一接縫下受測。
- **受測模組與範圍**：
  - 套件公開介面：驗證 `data_manager.__all__` 與子模組可由根層正確匯入。
  - `student_manager`：五個 CRUD 函式的正常路徑、各欄位無效值觸發 `ValidationError`、重複新增觸發 `DuplicateIdError` 且不覆寫、查無／更新無／刪除無目標觸發 `NotFoundError`、2 參數 `replace_student(student_list, new_student)` 就地覆寫成功且主鍵不存在時拋出 `NotFoundError`（不支援 3 參數呼叫亦不拋出 `DuplicateIdError`）、重複刪除防護。
  - `course_manager`：既有五個 CRUD 回歸驗證（含 2 參數 `replace_course(course_list, new_course)` 不可變主鍵就地覆寫成功與查無主鍵拋出 `NotFoundError`，不支援 3 參數呼叫亦不拋出 `DuplicateIdError`），以及四個條件查詢函式在模擬資料與自訂邊界資料下的精確比對、多時段跨日課程命中、剩餘名額預設門檻（`min_seats=1`）與自訂門檻（含 `0`、剛好相等、額滿與超額邊界）、回傳 `list[str]` 保留 `course_list` 插入順序、查無結果回傳 `[]`、每次呼叫回傳全新 `list[str]`（修改回傳清單不影響原字典或後續查詢）、以保序代號交集（如 `[c for c in r1 if c in set(r2)]`）進行多條件組合並經由 `find_course_by_code`／`courses[code]` 取得最新實體，以及各類非法查詢參數（空白字串、多字元或越界星期、未知必選修、負數／布林／非整數名額）拋出 `ValidationError`。
  - 專案通用防護檢查：確認所有新增與修改模組通過無全域可變狀態、無 `input()` 呼叫、無裸 `except` 與單檔無標準輸入安全匯入檢查。
- **既有測試參考（Prior Art）**：
  - 沿用專案 `pytest` 參數化測試風格與共用 fixture 工廠模式（比照 `make_course_sample` 擴充 `make_student_sample`，並搭配 `seed_data` 模擬資料驗證真實資料分佈）。
  - 測試目錄命名與套件名稱對齊為 `data_manager`，並遵守專案既有的通用規格防護測試與 Ruff 靜態檢查規則。
- **TDD 開發節奏**：嚴格依循 `Requirement → Test (Red) → Implementation (Green) → Refactor → Regression Test` 漸進開發，每個功能區塊皆先確認新測試失敗後再撰寫最小實作。

## Out of Scope

- **教室資料管理（`classroom_manager`）**：教室初始資料由 `datamodel` 載入，場地篩選與配置歸屬 F4 模組。
- **課程刪除防呆與加退選／課程取消程序**：刪除有人選修課程之攔截、退選與選課人數同步歸屬 F2 選課模組。
- **跨實體參照檢查與選課限制檢查**：如課程教室是否存在、學生已選課號是否存在、衝堂檢查及學分上限檢查。
- **學生多條件複合查詢與 F5 多條件偏好篩選**：學生端僅提供主鍵查詢與基礎 CRUD；包含不可上課時段、學分上下限與偏好星期的候選課程篩選歸屬 F5 模組。
- **命令列互動介面（CLI）**：使用者輸入選單與終端機輸出排版留待系統整合階段處理。

## Further Notes

- **實作與測試歷程**：
  - 初版 F1 透過 3 張垂直切片 Ticket 分支（`ticket/01-align-seam`、`ticket/02-student-crud`、`ticket/03-course-queries`）採 TDD 漸進開發並整合於 `feat/data-manager-f1` 分支（commit `2a28ede`），經雙軸 Code Review（Standards 與 Spec）確認無違規或遺漏。
  - 後續於 `refactor/data-manager-contracts` 分支進行契約重構，將四個課程條件查詢統一改為回傳 `list[str]`，並將 `replace_course` 與 `replace_student` 簡化為 2 參數不可變主鍵就地替換，同步更新實作、自動化測試、`src/data_manager/README.md` 與本 ADR 規格。
- **規格歸檔**：依專案 `AGENTS.md` 規範，將原暫存於 `docs/.scratch/spec.md` 之規格正式歸檔於此，並依 `docs/SPEC.md` 規範第 11 條維護下方規格變更紀錄。

## 規格變更紀錄（Revision History）

| 修訂階段／分支 | 變更項目 | 變更內容 | 變更原因（Why） |
| :--- | :--- | :--- | :--- |
| `refactor/data-manager-contracts` | `course_manager` 四個條件查詢函式（`find_courses_by_teacher`、`find_courses_by_day`、`find_courses_by_category`、`find_courses_by_remaining_seats`） | 回傳型別由 `dict[str, Course]` 改為 `list[str]`（依 `course_list` 插入順序回傳符合條件之課程代號；查無結果回傳 `[]`；每次回傳全新 `list[str]`；查詢參數 `ValidationError` 驗證維持不變）。多條件篩選改以保序代號交集（如 `[c for c in r1 if c in set(r2)]`）組合，並經由 `find_course_by_code` 或 `courses[code]` 讀取最新 `Course` 實體。 | 強制單一事實來源（Single Source of Truth）的 ID 傳遞，避免跨函式或呼叫端持有過時（stale）的 `Course` 實體參照，並使篩選結果與跨模組課程代號清單格式一致。 |
| `refactor/data-manager-contracts` | `replace_course` 與 `replace_student` | 簽章由 3 參數改為 2 參數（`replace_course(course_list, new_course)`、`replace_student(student_list, new_student)`），強制主鍵（`code`、`student_id`）不可變；僅檢查新實體主鍵是否存在（不存在拋出 `NotFoundError`），存在則就地覆寫，移除以 `replace_*` 更動主鍵之行為與 `DuplicateIdError` 例外。 | 防止就地改號在 `Student.enrolled_courses` 等處留下懸空參照（dangling references），並避免透過 `replace_*` 改號繞過課程／學生刪除防呆檢核；若需變更主鍵須顯式執行 `delete_*` + `add_*`。 |
