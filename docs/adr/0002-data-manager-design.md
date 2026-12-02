# F1 課程與學生資料管理模組（data_manager）規格

> **狀態**：已實作（對應 commit `2a28ede`）  
> **現行使用文件**：[src/data_manager/README.md](../../src/data_manager/README.md)  

## Problem Statement

目前系統已完成基礎資料模型層（`datamodel`），提供具欄位自我驗證能力的 `Course`、`Student` 實體與統一例外階層，但負責 F1「課程與學生資料管理」的 `data_manager` 套件尚未完整：

1. **缺乏學生資料管理介面**：僅完成課程端五項基礎增刪改查操作，尚未提供對稱的學生端建立、新增、依學號查詢、整筆替換與刪除介面。
2. **課程條件查詢尚未齊備**：目前僅支援依課程代號單筆查詢，尚未涵蓋 F1 規格要求的依授課教師、上課星期、必選修類別及剩餘名額查詢能力。
3. **套件根層公開介面未定義**：套件根層尚未匯出 `course_manager` 與 `student_manager` 子模組，外部模組無法依文件約定的統一入口匯入。
4. **模組文件與測試接縫待補齊**：學生管理與課程條件查詢的使用說明尚未寫入模組文件，既有範例存在舊版時段字串格式，且測試目錄命名與單一公開測試接縫尚待對齊。

## Solution

在既有 `datamodel` 之上補齊 `data_manager` 套件，專注完成 F1 課程與學生資料管理核心功能：

1. **對稱的學生管理子模組（`student_manager`）**：比照既有 `course_manager` 的設計契約，提供 `create_student`、`add_student`、`find_student_by_id`、`replace_student` 與 `delete_student` 五個純資料集合操作函式。
2. **可串接組合的課程條件查詢（`course_manager`）**：保留既有五個課程基礎操作不變，新增 `find_courses_by_teacher`、`find_courses_by_day`、`find_courses_by_category` 與 `find_courses_by_remaining_seats` 四個獨立查詢函式；統一接收並回傳以課程代號為鍵的新字典 `dict[str, Course]`，支援單條件篩選與多條件鏈式組合，查無結果回傳空字典 `{}`，傳入非法查詢參數則拋出 `ValidationError`。
3. **單一公開套件入口與合規匯入**：於 `data_manager` 套件根層以絕對匯入公開 `course_manager` 與 `student_manager`，確保同時符合外部匯入體驗與專案單檔匯入防護檢查。
4. **TDD 漸進驗證與文件同步**：以套件根層公開介面為單一測試接縫，採 TDD 流程補齊自動化測試與測試工廠，並同步更新模組說明文件。

## User Stories

1. As a 後續功能模組開發者（F2～F10）, I want 透過 `from data_manager import course_manager, student_manager` 統一匯入課程與學生管理子模組, so that 跨模組呼叫有一致且符合靜態防護規則的公開入口。
2. As a 學生管理呼叫端, I want 呼叫 `create_student` 並明確傳入全部六個學生欄位以建立 `Student` 實體, so that 任何缺漏或格式不合法的欄位（含誤傳 `None`）皆由底層資料模型一致攔截並拋出 `ValidationError`。
3. As a 學生管理呼叫端, I want 呼叫 `add_student` 將學生加入以學號為鍵的學生字典, so that 新學生可被 $O(1)$ 索引存取。
4. As a 學生管理呼叫端, I want 在 `add_student` 遇到重複學號時收到 `DuplicateIdError` 且原學生字典保持不變, so that 既有學生資料不會被意外覆蓋。
5. As a 學生管理呼叫端, I want 呼叫 `find_student_by_id` 依學號取得對應的 `Student` 物件，並在學號不存在時收到 `NotFoundError`, so that 單筆主鍵查詢能明確區分找到實體與查無對象。
6. As a 學生管理呼叫端, I want 呼叫 `replace_student` 就地更新指定學號的學生資料，並支援同時變更學號（移除舊鍵、寫入新鍵）, so that 學號更正與一般欄位修改可透過同一介面完成。
7. As a 學生管理呼叫端, I want `replace_student` 在原始學號不存在時拋出 `NotFoundError`、在變更後的新學號與既有其他學生衝突時拋出 `DuplicateIdError` 且完全不更動原字典, so that 更新失敗時系統狀態維持原子性。
8. As a 學生管理呼叫端, I want 呼叫 `delete_student` 依學號移除學生，並在學號不存在或重複刪除時收到 `NotFoundError`, so that 刪除操作的成功與異常行為明確可預期。
9. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_teacher` 依授課教師姓名精確篩選課程並取得 `dict[str, Course]`, so that 我能快速列出特定教師開設的所有課程。
10. As a 課程查詢呼叫端, I want 在傳入空白或非字串的教師參數給 `find_courses_by_teacher` 時收到 `ValidationError`, so that 錯誤的查詢輸入不會被靜默當成查無資料。
11. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_day` 傳入合法星期字元（`"1"`～`"7"`），找出上課時段包含該星期的所有課程, so that 每週多次上課的課程只要任一時段落在該星期即能被正確檢出。
12. As a 課程查詢呼叫端, I want 在傳入非單一合法星期字元（例如 `"8"`、`"12"`、`"Mon"` 或空字串）給 `find_courses_by_day` 時收到 `ValidationError`, so that 呼叫端誤用星期格式時能立即被發現。
13. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_category` 依領域常數允許的必選修類別（`"必修"`、`"選修"`）篩選課程，並在傳入未知類別時收到 `ValidationError`, so that 課程類別查詢與資料模型的領域詞彙保持一致。
14. As a 課程查詢呼叫端, I want 呼叫 `find_courses_by_remaining_seats` 篩選剩餘名額（`capacity - enrolled`）大於等於指定門檻的課程，且未傳入門檻時預設為 `1`, so that 不帶額外參數即可直接查出所有尚未額滿的可選課程，同時也能指定更高名額門檻（含 `0`）。
15. As a 課程查詢呼叫端, I want 在傳入負數、非整數或布林值（如 `True` / `False`）作為 `min_seats` 時收到 `ValidationError`, so that Python 中 `bool` 繼承 `int` 的陷阱與無效門檻不會產生錯誤篩選結果。
16. As a 課程查詢呼叫端, I want 四個課程條件查詢函式皆接收並回傳以課程代號為鍵的 `dict[str, Course]`, so that 我能將多個查詢函式直接鏈式串接以達成複合條件篩選，且結果仍支援以課程代號 $O(1)$ 存取。
17. As a 課程查詢呼叫端, I want 四個課程條件查詢在沒有符合條件的課程時回傳空字典 `{}` 而非拋出 `NotFoundError`, so that 一般條件篩選與主鍵單筆查詢遵循 ADR-0001「業務查詢回傳空集合、操作目標缺失才拋例外」的分工原則。
18. As a 課程查詢呼叫端, I want 四個課程條件查詢每次皆回傳全新的字典容器並保留原字典鍵值順序, so that 對查詢結果字典進行增刪不會污染原始課程集合，且輸出順序穩定可預期。
19. As a 課程管理維護者, I want 保留既有 `course_manager` 五個基礎操作（`create_course`、`add_course`、`find_course_by_code`、`replace_course`、`delete_course`）的純資料管理邊界，不在 F1 強制綁定退選防呆或跨實體參照檢查, so that F1 維持單一職責與最小參數粒度，將選課業務限制留給後續模組處理。
20. As a 團隊成員與程式碼檢視者, I want 模組說明文件完整記載 `course_manager` 與 `student_manager` 的所有公開函式簽章、參數、回傳值、例外與可直接執行的合法範例, so that 其他成員在跨模組整合與 Code Review 時能直接依文件使用。

## Implementation Decisions

### 1. 套件範圍與公開匯出契約

- `data_manager` 僅聚焦於 F1 課程與學生資料管理，包含兩個業務子模組：`course_manager` 與 `student_manager`，不納入教室管理或互動式命令列選單。
- 套件根層定義 `__all__ = ["course_manager", "student_manager"]`，僅匯出這兩個子模組，不在套件根層重複匯出各別函式。
- 依循 ADR-0001 的實作規範，套件內部一律採用絕對匯入（從 `data_manager` 與 `datamodel` 匯入所需模組、實體、常數與例外），確保單檔動態載入檢查不會因相對匯入無父套件而失敗，且不定義任何可變模組層級全域變數。

### 2. `student_manager` 基礎 CRUD 介面契約

沿用既有 `course_manager` 原型已確立的函式命名與錯誤處理模式，對稱提供五個函式（以下型別簽章整理自既有 `course_manager` 原型契約）：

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
def replace_student(student_list: dict[str, Student], student_id: str, new_student: Student) -> None: ...
def delete_student(student_list: dict[str, Student], student_id: str) -> None: ...
```

- `create_student`：明確要求全部六個參數，不提供預設值，直接委派 `Student(...)` 建構與欄位驗證；任何欄位錯誤皆由 `Student` 拋出 `ValidationError`。
- `add_student`：若 `student.student_id` 已存在於 `student_list`，拋出 `DuplicateIdError` 且不覆寫既有紀錄；否則以 `student.student_id` 為鍵就地寫入。
- `find_student_by_id`：若 `student_id` 不存在於 `student_list`，拋出 `NotFoundError`；否則回傳該 `Student` 實體。
- `replace_student`：先檢查原始 `student_id` 是否存在（不存在拋出 `NotFoundError`），再檢查當 `new_student.student_id != student_id` 時新學號是否已存在於 `student_list`（已存在拋出 `DuplicateIdError`）；兩項檢核皆通過後，才移除舊鍵並以 `new_student.student_id` 寫入新實體，確保失敗時原集合完全不變。
- `delete_student`：若 `student_id` 不存在於 `student_list`，拋出 `NotFoundError`；否則將該鍵自字典移除。

### 3. `course_manager` 條件查詢介面與驗證契約

保留既有五個課程 CRUD 函式行為不變，新增四個可串接的條件查詢函式（延伸自既有 `course_manager` 原型契約）：

```python
def find_courses_by_teacher(course_list: dict[str, Course], teacher: str) -> dict[str, Course]: ...
def find_courses_by_day(course_list: dict[str, Course], day: str) -> dict[str, Course]: ...
def find_courses_by_category(course_list: dict[str, Course], category: str) -> dict[str, Course]: ...
def find_courses_by_remaining_seats(course_list: dict[str, Course], min_seats: int = 1) -> dict[str, Course]: ...
```

- **共通回傳契約**：四個函式皆依 `course_list` 原有迭代順序篩選並回傳全新的 `dict[str, Course]`（以 `course.code` 為鍵）；當無任何課程符合條件時回傳 `{}`，不拋出 `NotFoundError`。
- **查詢參數驗證與比對規則**（參數不合法時一律拋出 `datamodel.ValidationError`）：
  - `find_courses_by_teacher`：`teacher` 須為去掉前後空白後非空的 `str`；以 `course.teacher == teacher` 進行精確比對。
  - `find_courses_by_day`：`day` 須為 `str`、長度為 `1` 且屬於 `datamodel.DAYS`（避免如 `"12"` 因字串子序列檢查誤判通過）；只要 `course.slots` 中任一時段滿足星期碼等於 `day`（即 `slot[0] == day`）即納入結果。
  - `find_courses_by_category`：`category` 須為 `str` 且屬於 `datamodel.COURSE_CATEGORIES`（`"必修"` 或 `"選修"`）；以 `course.category == category` 精確比對。
  - `find_courses_by_remaining_seats`：`min_seats` 預設為 `1`，須為非 `bool` 的 `int` 且 `min_seats >= 0`；滿足 `course.capacity - course.enrolled >= min_seats` 的課程即納入結果。

### 4. 業務驗證邊界決策

- 單筆欄位型別與格式合法性完全交由 `datamodel` 實體建構子把關。
- `data_manager` 僅負責集合鍵值存在性／唯一性檢查（`NotFoundError`、`DuplicateIdError`）與上述四個查詢函式的查詢參數合法性檢查（`ValidationError`）。
- 不在 `data_manager` 執行 `enrolled <= capacity`、退選／課程取消刪除防呆或跨實體參照完整性檢查（如教室代碼是否存在、學生已選課號是否存在），維持各函式僅接收單一實體字典的最小參數粒度。

### 5. 文件同步決策

- 更新套件說明文件：補充查詢參數驗證可能拋出的 `ValidationError` 說明、修正既有 `create_course` 範例中的時段格式為合法的 `"<星期>-<節次>"` 格式，並補齊四個課程條件查詢函式與五個學生管理函式的完整規格與範例。

## Testing Decisions

- **什麼是好的測試**：測試僅驗證外部可觀察行為（回傳實體與字典內容、原集合就地異動或失敗時保持不變、回傳新字典與原集合的容器隔離性、拋出的公開例外型別），不依賴或斷言任何模組內部私有輔助函式。
- **單一測試接縫（Single Testing Seam）**：全數功能測試統一透過套件根層公開介面 `from data_manager import course_manager, student_manager` 呼叫，確保套件匯出契約與子模組行為在同一接縫下受測。
- **受測模組與範圍**：
  - 套件公開介面：驗證 `data_manager.__all__` 與子模組可由根層正確匯入。
  - `student_manager`：五個 CRUD 函式的正常路徑、各欄位無效值觸發 `ValidationError`、重複新增觸發 `DuplicateIdError` 且不覆寫、查無／更新無／刪除無目標觸發 `NotFoundError`、變更學號成功與新學號衝突時保持原集合不變、重複刪除防護。
  - `course_manager`：既有五個 CRUD 回歸驗證，以及四個條件查詢函式在模擬資料與自訂邊界資料下的精確比對、多時段跨日課程命中、剩餘名額預設門檻（`min_seats=1`）與自訂門檻（含 `0`、剛好相等、額滿與超額邊界）、查無結果回傳 `{}`、回傳新字典修改不影響原字典、多查詢函式鏈式組合，以及各類非法查詢參數（空白字串、多字元或越界星期、未知必選修、負數／布林／非整數名額）拋出 `ValidationError`。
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

- **實作與測試結果**：透過 3 張垂直切片 Ticket 分支（`ticket/01-align-seam`、`ticket/02-student-crud`、`ticket/03-course-queries`）採 TDD 漸進開發並整合於 `feat/data-manager-f1` 分支，經雙軸 Code Review（Standards 與 Spec）確認無違規或遺漏。
- **規格歸檔**：依專案 `AGENTS.md` 規範，將原暫存於 `docs/.scratch/spec.md` 之規格正式歸檔於此。
