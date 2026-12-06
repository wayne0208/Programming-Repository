# `王界誠` ｜ `112AB0050` ｜ `HW5`

![Git](./pictures/hw5_git.png)

## 一、負責模組說明

1. **datamodel模組**

    使用dataclass物件作為資料介面的實現，並封裝成`datamodel`模組供後續實作方便導入使用，告別過去用雷霆大多重List的`model.py`。  

    有四個主要的資料實體：`Course`、`Student`、`Classroom`、`Activity`  
    以及定義三種錯誤供錯誤捕捉使用：`ValidationError`、`NotFoundError`、`DuplicateIdError`

2. **重構F1**

    因應`model.py`改成`datamodel`模組，將已經實現的F1功能重寫，並用`data_manager`模組作為給外部導入的介面。

    主要是封裝對`dict[str, dataclass]`的操作。

## 二、測試結果

1. `datamodel`與AI進行多輪討論後，由AI設計出93條測試案例。

2. 採用TDD開發方式，先初步實現每一個函式的基礎功能，再考慮到邊際情況設計更多測試案例。

## 三、Review 其他成員程式紀錄

解決F5功能的衝突（根目錄README.md沒同步的關係），並合併F5的PR請求。

## 四、AI使用記錄

![Agent](./pictures/hw5_agent.png)
