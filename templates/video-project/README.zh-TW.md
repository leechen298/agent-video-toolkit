# 專案檔案整理建議

[English](README.md) · [简体中文](README.zh-CN.md) · 繁體中文 · [日本語](README.ja.md)

說說你想拍什麼、喜歡怎樣的畫面。Agent 負責製作、檢查和整理檔案。你看試片、提出修改意見，最後確認喜歡的版本。

沿用你習慣的做法，下面的資料夾配置僅供參考。先做一集裡的第一個鏡頭，短片用這一集就夠了。隨著故事發展，再視需要增加鏡頭或集數。

需要參考時，Agent 可以在本機尋找 `agent-video-toolkit`。找不到時可詢問位置，或建議取得同意後複製[公開工具庫](https://github.com/leechen298/agent-video-toolkit)。不合用就採用其他資源，無須下載或連結。

## 找到鏡頭，接續上次的進度

即使剪輯順序改變，也保留原鏡號。在[專案登記表](Studio/project.json)查完整編號，依 `path` 找到鏡頭。第一個鏡頭就在這裡。

`Make/S01/EP001/Sequences/SQ010/Shots/SH0010/`

在鏡頭的 `Studio/status.json` 裡，用 `feedback` 留下方便下次接手的紀錄。`selected` 只記確認採用的定稿。編號最大的版本可能還在測試。

> SH0010 · 剪輯用的是 v001。下次看 `Processing/v002/Previews/first-look.html`，讓最後一個動作多停一會兒，再比較兩版。

## 分清原始素材、試片和定稿

- 共用的原始素材放在 [Materials](Materials/README.md)。修改後另編號、另存路徑，讓舊剪輯仍能找到原始素材。
- 可編輯的檔案放在 `Processing/v001/Build/`，試片放在 `Processing/v001/Previews/`。[修改](Rules/Revision.md)時另開 `Processing/v002/`，保留上一版。
- 如果確認採用 `v001`，把成片、做法、輸入版本和確認紀錄放在 `Finished/v001/`。在單集的 `Editing/` 記下剪輯用了哪一版鏡頭，各版成片分別匯出到 `Delivery/`。

## 清理前先保護作品

成片另做備份。即使剪掉鏡頭，也保留原始素材、未完成的工作和歷次定稿。只考慮清理閒置且能重建的快取，例如 `Cache/Proxies/` 中的代理檔。先查[其他參照和保留紀錄](Rules/Storage.md)，驗證能還原，取得授權後再刪除。

只有使用檢查、新增鏡頭和演練還原的[選用腳本](Tools/README.md)時，才需要遵循標準目錄和[清單格式（簡體中文）](FORMAT.zh-CN.md)。檢查通過不代表定稿或獲准刪除。
