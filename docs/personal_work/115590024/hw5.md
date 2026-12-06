# 李旻頵 ｜ 115590024 ｜ 第 10 週個人作業報告 (Iteration 4)

## 一、 本週實際工作紀錄與負責模組說明

### 1. F5 多條件課程篩選模組重構（`src/f5_filter/`）
- **架構升級與規格對接**：配合團隊最新導入的 `datamodel` 套件與 CI 規範，將原本依賴二維串列索引與內部 `input()` 的舊版程式，重構為純函式套件 `src/f5_filter/F5.py`。
- **實作重點**：透過函式參數接收課程字典 `dict[str, Course]` 與六項篩選條件（必修、希望課程、學分上下限、不可上課時段、偏好星期），利用集合運算（交集 `&`、聯集 `|`）進行名額檢核、時段衝突排除與動態學分累計，並回傳結構化結果字典。
- **自動化測試與覆蓋率**：新增 `tests/test_F5.py` 共 8 項測試案例，通過 `pytest` 驗證並使用 `coverage` 工具產出分支覆蓋率報告。

### 2. F6 資料儲存與容錯載入模組（`src/f6_storage/`，完整 TDD 開發）
- **需求規格（Requirement）**：
  - `save_to_json`：將課程、學生、教室、活動字典序列化並儲存為外部 JSON 檔案，若目標目錄不存在須自動建立。
  - `load_from_json`：重新啟動後從指定目錄載入資料；遇到缺檔、JSON 語法損毀、單筆資料格式錯誤（`ValidationError`）或重複主鍵時，僅略過異常紀錄並回傳警告清單 `warnings`，確保系統不異常終止。
- **程式架構與例外處理**：呼叫各實體 `.to_dict()` 與 `.from_dict()` 進行轉換，並使用 `try...except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError)` 進行多層次例外捕捉與防呆。

---

## 二、 個人貢獻之 Git 提交紀錄

- **GitHub 帳號**：`A-in-g`
- **主要分支與 Pull Request**：
  - `feature/F5`（PR #13）：完成 `src/f5_filter/` 套件化與 8 項單元測試並合併至 `main`。
  - `feature/F6-storage`：嚴格遵循 TDD 順序（先提交紅燈測試 `3480d80` ➡️ 再提交綠燈實作 `7bfaccc` ➡️ 最後完成格式重構與回歸測試 `6cd2e37`）。

![F6 TDD Git 提交時間軸紀錄](./pictures/f6_tdd_commits.png)

---

## 三、 TDD 完整開發過程與測試結果（F6 與 F5）

### 1. F6 測試驅動開發（Requirement → Test → Red → Green → Refactor → Regression Test）
1. **Test / Red（紅燈階段）**：先建立 `tests/test_F6_storage.py` 撰寫 T01～T06 測試案例，執行 `uv run pytest tests/test_F6_storage.py` 確認因尚未實作模組而報錯失敗（`ModuleNotFoundError`），並先行提交紅燈 Commit（`3480d80`）。

![F6 TDD 紅燈測試截圖](./pictures/f6_tdd_red.png)

2. **Green & Refactor & Regression Test（綠燈與回歸測試階段）**：實作 `src/f6_storage/storage.py` 使 6 項測試全數通過（`6 passed`），接著執行 `uv run ruff check` 與 `uv run ruff format` 統一排版，最後執行完整 `uv run pytest` 確認全專案 **626 項回歸測試全數通過（626 passed）**。

![F6 TDD 綠燈與全專案回歸測試截圖](./pictures/f6_tdd_green_regression.png)

| 測試編號 | 測試類型 | 測試情境說明 | 預期結果 | 實際結果 |
| :--- | :--- | :--- | :--- | :--- |
| **T01** | 正常 | 儲存 4 類資料為 JSON 後重新載入 | 警告為空且資料與原集合完全一致 | 通過 |
| **T02** | 邊界 | 目標資料夾尚未存在時執行存檔 | 自動建立多層目錄並產出 4 個 JSON 檔 | 通過 |
| **T03** | 邊界 | 讀取不存在的目錄 | 不崩潰，回傳空集合與 4 筆缺檔警告 | 通過 |
| **T04** | 錯誤 | JSON 檔案內容損毀（語法錯誤） | 捕捉 `JSONDecodeError` 並記錄警告 | 通過 |
| **T05** | 錯誤 | 單筆資料格式錯誤（學分為 0） | 僅略過該筆無效資料並保留其餘 20 門課 | 通過 |
| **T06** | 錯誤 | 檔案內出現重複主鍵代碼（`CS001`） | 保留第一筆合法資料並記錄重複警告 | 通過 |

### 2. F5 單元測試與程式碼覆蓋率報告
- 針對 `src/f5_filter/F5.py` 執行 8 項自動化測試（涵蓋正常排課、名額已滿、必修互衝、條件矛盾、學分上下限與留白自動補課）並透過 `coverage` 測量覆蓋率：

![F5 覆蓋率報表截圖](./pictures/hw5.coverage_f5.jpg)

---

## 四、 Review 其他成員程式紀錄

- **審查對象與模組**：組員／學長負責之 `src/data_manager/`（`course_manager.py` 與 `student_manager.py`，整合原 F1 課程與學生管理功能）。
- **審查方式**：閱讀 `docs/adr/0002-data-manager-design.md` 架構決策書、檢視原始碼實作並執行 `tests/data_manager/` 測試套件。
- **優點與學習收穫**：
  1. **嚴格保護主鍵不變性**：在 `replace_course` 與 `replace_student` 中禁止修改課程代碼（`code`）與學號（`student_id`），並簡化為兩參數呼叫，有效避免關聯資料錯亂。
  2. **介面契約高度一致**：條件查詢統一回傳代碼字串清單 `list[str]`，可直接無縫傳入 `f5_filter` 的參數中，大幅提升模組間的協作效率。
  3. **完整的壓力與邊界測試**：在 `test_course.py` 中設計了單一欄位錯誤捕捉與 1000 次連續新增效能測試，確保資料層穩定度。

---

## 五、 個人 AI 協作與反思紀錄

- **使用工具與用途**：使用 AI 輔助進行架構重構、TDD 測試案例發想與靜態規範（Ruff / CI Guardrails）除錯。
- **關鍵 Prompt 與調整過程**：
  - *Prompt 1*：「請協助將原本使用二維串列與 `input()` 的 `F5.py` 重構為對接 `datamodel` 套件（`dict[str, Course]`）且無全域變數的純函式版本。」
  - *Prompt 2*：「請依照 TDD 流程，先為 F6（JSON 存檔與單筆容錯載入）設計涵蓋正常、邊界與格式錯誤的 `pytest` 測試案例。」
- **驗證與反思**：AI 產生的初版測試程式碼曾出現單行中文註解超過 120 字元（觸發 Ruff `E501` 警告）以及變數命名包含大寫字母（觸發 `N806` 警告）的情況；透過本機執行 `uv run ruff check` 與 `uv run pytest` 逐一人工檢視並修正後，深刻體會到自動化 CI 工具與嚴格執行「先紅燈、後綠燈」TDD 紀律對團隊開發品質的重要性。

