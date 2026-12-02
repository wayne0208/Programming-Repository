# F1模組 - 課程和學生資料管理模組

## 簡介

替`Student`和`Course`的物件包裝了基礎的操作函式，驗證資料合法性由`datamodel`處理而非本模組

會丟出兩種錯誤：

- `DuplicateIdError`
- `NotFoundError`

錯誤的實作在`datamodel`而非本模組

使用以下方式導入：

```python
from f1_data_model import course_manager, student_manager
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
  course = create_course(
      code="CS101",
      name="計算機概論",
      credits=3,
      category="必修",
      teacher="王大明",
      capacity=60,
      enrolled=0,
      room="E101",
      slots=["Mon 1", "Mon 2"]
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
  add_course(courses, course)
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
  target = find_course_by_code(courses, "CS101")
  ```

---

### 4. `replace_course`

以新的 `Course` 物件整筆替換課程清單中的既有課程（支援同時變更課程編號）。

- **函式簽名**：

  ```python
  def replace_course(
      course_list: dict[str, Course],
      course_code: str,
      new_course: Course
  ) -> None
  ```

- **參數說明**：

  | 參數名稱 | 型別 | 說明 |
  | :--- | :--- | :--- |
  | `course_list` | `dict[str, Course]` | 儲存課程的字典 |
  | `course_code` | `str` | 欲被替換的原始課程編號 |
  | `new_course` | `Course` | 用於覆蓋的新課程物件 |

- **回傳值**：`None`
- **拋出例外**：
  - `NotFoundError`：當原始 `course_code` 不存在於 `course_list` 中時拋出。
  - `DuplicateIdError`：當變更課程編號（`new_course.code != course_code`），且新編號已存在於 `course_list` 中時拋出。
- **使用範例**：

  ```python
  updated_course = create_course(..., code="CS102", name="計算機概論（進階）")
  replace_course(courses, "CS101", updated_course)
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
  delete_course(courses, "CS102")
  ```

## student_manager.py
