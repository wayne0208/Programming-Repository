# F1模組 - 課程和學生資料管理模組

## 簡介

替`Student`和`Course`的物件包裝了基礎的操作函式，實體欄位合法性驗證由`datamodel`處理，查詢函式參數驗證與集合檢查則於本模組拋出對應例外

會丟出三種錯誤：

- `DuplicateIdError`
- `NotFoundError`
- `ValidationError`（`create_*` 欄位驗證失敗與條件查詢參數不合法時拋出）

錯誤的實作在`datamodel`而非本模組

使用以下方式導入：

```python
from data_manager import course_manager, student_manager
```

詳細的函式介紹參考以下內容

## course_manager.py

### 1. `create_course`

建立並回傳一個新的 `Course` 實體。

- **函式簽名**：

  ```python
  def create_course(
      code: str,
      name: str,
      credits: int,
      category: str,
      teacher: str,
      capacity: int,
      enrolled: int,
      room: str,
      slots: list[str]
  ) -> Course
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `code` | `str` | 課程編號（唯一識別碼） |
  | `name` | `str` | 課程名稱 |
  | `credits` | `int` | 學分數 |
  | `category` | `str` | 課程類別（如：必修、選修） |
  | `teacher` | `str` | 授課教師姓名 |
  | `capacity` | `int` | 修課人數上限 |
  | `enrolled` | `int` | 目前已選課人數 |
  | `room` | `str` | 上課教室 |
  | `slots` | `list[str]` | 上課時段清單 |

- **回傳值**：`Course` — 新建立的課程物件。
- **使用範例**：

  ```python
  from data_manager import course_manager
  from datamodel import Course

  course = course_manager.create_course(
      code="CS101",
      name="計算機概論",
      credits=3,
      category="必修",
      teacher="王大明",
      capacity=60,
      enrolled=0,
      room="E101",
      slots=["1-1", "1-2"],
  )
  ```

---

### 2. `add_course`

將一筆 `Course` 物件加入至課程清單字典中（以 `course.code` 作為鍵值）。

- **函式簽名**：

  ```python
  def add_course(
      course_list: dict[str, Course],
      course: Course
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典（以課程編號為 key） |
  | `course` | `Course` | 欲新增的課程物件 |

- **回傳值**：`None`
- **拋出例外**：
  - `DuplicateIdError`：當 `course.code` 已存在於 `course_list` 中時拋出。
- **使用範例**：

  ```python
  courses: dict[str, Course] = {}
  course_manager.add_course(courses, course)
  ```

---

### 3. `find_course_by_code`

依據課程編號從課程清單中查詢對應的 `Course` 物件。

- **函式簽名**：

  ```python
  def find_course_by_code(
      course_list: dict[str, Course],
      course_code: str
  ) -> Course
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `course_code` | `str` | 欲查詢的課程編號 |

- **回傳值**：`Course` — 符合該編號的課程物件。
- **拋出例外**：
  - `NotFoundError`：當 `course_code` 不存在於 `course_list` 中時拋出。
- **使用範例**：

  ```python
  target = course_manager.find_course_by_code(courses, "CS101")
  ```

---

### 4. `replace_course`

以新的 `Course` 物件就地替換課程清單中的既有課程（**主鍵 `code` 不可變更**）。若需變更課程編號，請依序呼叫 `delete_course` 與 `add_course`。

- **函式簽名**：

  ```python
  def replace_course(
      course_list: dict[str, Course],
      new_course: Course,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `new_course` | `Course` | 用於覆蓋的新課程物件（以 `new_course.code` 對應既有課程；不可藉此函式變更主鍵） |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `new_course.code` 不存在於 `course_list` 中時拋出（原字典保持不變）。
- **使用範例**：

  ```python
  updated_course = course_manager.create_course(
      code="CS101",
      name="計算機概論（進階）",
      credits=3,
      category="必修",
      teacher="王大明",
      capacity=60,
      enrolled=0,
      room="E101",
      slots=["1-1", "1-2"],
  )
  course_manager.replace_course(courses, updated_course)
  ```

---

### 5. `delete_course`

依據課程編號從課程清單中移除指定課程。

- **函式簽名**：

  ```python
  def delete_course(
      course_list: dict[str, Course],
      course_code: str
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `course_code` | `str` | 欲刪除的課程編號 |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `course_code` 不存在於 `course_list` 中時拋出。
- **使用範例**：

  ```python
  course_manager.delete_course(courses, "CS101")
  ```

---

### 6. `find_courses_by_teacher`

依據授課教師姓名精確篩選課程，依 `course_list` 插入順序回傳符合條件的課程編號清單 `list[str]`（每次呼叫皆回傳全新串列）。

- **函式簽名**：

  ```python
  def find_courses_by_teacher(
      course_list: dict[str, Course],
      teacher: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `teacher` | `str` | 欲查詢的授課教師姓名（去掉前後空白後不可為空） |

- **回傳值**：`list[str]` — 符合教師姓名的課程編號清單，保留 `course_list` 插入順序（查無結果回傳 `[]`；每次呼叫皆回傳全新 `list[str]`）。需要完整 `Course` 實體時，請透過 `course_manager.find_course_by_code(courses, code)` 或 `courses[code]` 向主字典查詢（單一事實來源）。
- **拋出例外**：
  - `ValidationError`：當 `teacher` 非 `str` 或去掉前後空白後為空字串時拋出。
- **使用範例**：

  ```python
  teacher_codes = course_manager.find_courses_by_teacher(courses, "王大明")
  ```

---

### 7. `find_courses_by_day`

依據上課星期篩選課程；只要課程任一上課時段落在指定星期即納入結果，依 `course_list` 插入順序回傳符合條件的課程編號清單 `list[str]`（每次呼叫皆回傳全新串列）。

- **函式簽名**：

  ```python
  def find_courses_by_day(
      course_list: dict[str, Course],
      day: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `day` | `str` | 星期代號，須為 `"1"`～`"7"` 的單一字元（屬於 `datamodel.DAYS`） |

- **回傳值**：`list[str]` — 該星期有排課的課程編號清單，保留 `course_list` 插入順序（查無結果回傳 `[]`；每次呼叫皆回傳全新 `list[str]`）。需要完整 `Course` 實體時，請透過 `course_manager.find_course_by_code(courses, code)` 或 `courses[code]` 向主字典查詢（單一事實來源）。
- **拋出例外**：
  - `ValidationError`：當 `day` 非長度為 `1` 且屬於 `DAYS` 的字串時拋出。
- **使用範例**：

  ```python
  monday_codes = course_manager.find_courses_by_day(courses, "1")
  ```

---

### 8. `find_courses_by_category`

依據必選修類別精確篩選課程，依 `course_list` 插入順序回傳符合條件的課程編號清單 `list[str]`（每次呼叫皆回傳全新串列）。

- **函式簽名**：

  ```python
  def find_courses_by_category(
      course_list: dict[str, Course],
      category: str,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `category` | `str` | 課程類別，須屬於 `datamodel.COURSE_CATEGORIES`（`"必修"` 或 `"選修"`） |

- **回傳值**：`list[str]` — 符合類別的課程編號清單，保留 `course_list` 插入順序（查無結果回傳 `[]`；每次呼叫皆回傳全新 `list[str]`）。需要完整 `Course` 實體時，請透過 `course_manager.find_course_by_code(courses, code)` 或 `courses[code]` 向主字典查詢（單一事實來源）。
- **拋出例外**：
  - `ValidationError`：當 `category` 非 `str` 或不屬於 `COURSE_CATEGORIES` 時拋出。
- **使用範例**：

  ```python
  required_codes = course_manager.find_courses_by_category(courses, "必修")
  ```

---

### 9. `find_courses_by_remaining_seats`

篩選剩餘名額（`capacity - enrolled`）大於等於指定下限的課程，依 `course_list` 插入順序回傳符合條件的課程編號清單 `list[str]`（每次呼叫皆回傳全新串列）。多條件複合篩選可透過保序代號交集組合，並一律經由 `find_course_by_code(courses, code)` 或 `courses[code]` 讀取最新 `Course` 實體，維持單一事實來源（Single Source of Truth）。

- **函式簽名**：

  ```python
  def find_courses_by_remaining_seats(
      course_list: dict[str, Course],
      min_seats: int = 1,
  ) -> list[str]
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `min_seats` | `int` | 最低剩餘名額下限（預設 `1`，須為非 `bool` 且 `>= 0` 的整數） |

- **回傳值**：`list[str]` — 剩餘名額滿足下限的課程編號清單，保留 `course_list` 插入順序（查無結果回傳 `[]`；每次呼叫皆回傳全新 `list[str]`）。
- **拋出例外**：
  - `ValidationError`：當 `min_seats` 為負數、非整數或布林值（`True` / `False`）時拋出。
- **使用範例**：

  ```python
  required_codes = course_manager.find_courses_by_category(courses, "必修")
  monday_codes = course_manager.find_courses_by_day(courses, "1")
  available_codes = course_manager.find_courses_by_remaining_seats(courses, min_seats=1)

  # 保序代號交集：取得星期一有課且尚有名額的必修課程編號
  available_monday_required_codes = [
      code
      for code in required_codes
      if code in set(monday_codes) and code in set(available_codes)
  ]

  # 單一事實來源查詢：透過 find_course_by_code(courses, code) 或 courses[code] 讀取最新實體
  available_monday_required = [
      course_manager.find_course_by_code(courses, code)
      for code in available_monday_required_codes
  ]
  ```

## student_manager.py

### 1. `create_student`

建立並回傳一個新的 `Student` 實體。

- **函式簽名**：

  ```python
  def create_student(
      student_id: str,
      name: str,
      department: str,
      credit_limit: int,
      enrolled_courses: list[str],
      enrolled_activities: list[str],
  ) -> Student
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student_id` | `str` | 學號（唯一識別碼，不可為空或空白） |
  | `name` | `str` | 學生姓名（不可為空或空白） |
  | `department` | `str` | 所屬系所／班級（不可為空或空白） |
  | `credit_limit` | `int` | 學分上限（須為大於 0 的整數，不可為 `bool`） |
  | `enrolled_courses` | `list[str]` | 已選課程代號清單（元素須為非空且不重複的字串） |
  | `enrolled_activities` | `list[str]` | 已報名活動代號清單（元素須為非空且不重複的字串） |

- **回傳值**：`Student` — 新建立且通過驗證的學生物件。
- **拋出例外**：
  - `ValidationError`：當任一欄位缺漏、型別不符（含列表欄位傳入 `None`）或格式不合法時由 `Student` 模型拋出。
- **使用範例**：

  ```python
  from data_manager import student_manager
  from datamodel import Student

  student = student_manager.create_student(
      student_id="1150101",
      name="王曉明",
      department="資工一",
      credit_limit=25,
      enrolled_courses=["CS001"],
      enrolled_activities=[],
  )
  ```

---

### 2. `add_student`

將一筆 `Student` 物件加入至學生清單字典中（以 `student.student_id` 作為鍵值）。

- **函式簽名**：

  ```python
  def add_student(
      student_list: dict[str, Student],
      student: Student,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student_list` | `dict[str, Student]` | 儲存學生的字典（以學號為 key） |
  | `student` | `Student` | 欲新增的學生物件 |

- **回傳值**：`None`
- **拋出例外**：
  - `DuplicateIdError`：當 `student.student_id` 已存在於 `student_list` 中時拋出（不覆寫既有資料）。
- **使用範例**：

  ```python
  students: dict[str, Student] = {}
  student_manager.add_student(students, student)
  ```

---

### 3. `find_student_by_id`

依據學號從學生清單中查詢對應的 `Student` 物件。

- **函式簽名**：

  ```python
  def find_student_by_id(
      student_list: dict[str, Student],
      student_id: str,
  ) -> Student
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student_list` | `dict[str, Student]` | 儲存學生的字典 |
  | `student_id` | `str` | 欲查詢的學號 |

- **回傳值**：`Student` — 符合該學號的學生物件。
- **拋出例外**：
  - `NotFoundError`：當 `student_id` 不存在於 `student_list` 中時拋出。
- **使用範例**：

  ```python
  target = student_manager.find_student_by_id(students, "1150101")
  ```

---

### 4. `replace_student`

以新的 `Student` 物件就地替換學生清單中的既有學生（**主鍵 `student_id` 不可變更**）。若需變更學號，請依序呼叫 `delete_student` 與 `add_student`。

- **函式簽名**：

  ```python
  def replace_student(
      student_list: dict[str, Student],
      new_student: Student,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student_list` | `dict[str, Student]` | 儲存學生的字典 |
  | `new_student` | `Student` | 用於覆蓋的新學生物件（以 `new_student.student_id` 對應既有學生；不可藉此函式變更主鍵） |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `new_student.student_id` 不存在於 `student_list` 中時拋出（原字典保持不變）。
- **使用範例**：

  ```python
  updated_student = student_manager.create_student(
      student_id="1150101",
      name="王大明",
      department="資工二",
      credit_limit=28,
      enrolled_courses=["CS001", "CS002"],
      enrolled_activities=["ACT001"],
  )
  student_manager.replace_student(students, updated_student)
  ```

---

### 5. `delete_student`

依據學號從學生清單中移除指定學生。

- **函式簽名**：

  ```python
  def delete_student(
      student_list: dict[str, Student],
      student_id: str,
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `student_list` | `dict[str, Student]` | 儲存學生的字典 |
  | `student_id` | `str` | 欲刪除的學號 |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當 `student_id` 不存在於 `student_list` 中時拋出。
- **使用範例**：

  ```python
  student_manager.delete_student(students, "1150101")
  ```
