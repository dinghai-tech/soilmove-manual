# 營建土石方資訊服務中心系統操作說明

內容在 Notion 編輯，經確認後由本儲存庫發布到 GitHub Pages。

## 第一次設定

1. 建立 Notion 內部整合，權限只開「讀取內容」，並只連接手冊主頁。
2. 在 Settings → Environments → `notion` → Add environment secret 新增 `NOTION_TOKEN`。金鑰不可寫進任何檔案。預覽與正式發布都要經 `notion` 環境的核准人核准才會執行。
3. 在 Settings → Pages 將 Source 設為 GitHub Actions。

## 發布

Actions → 發布手冊 → Run workflow。

- 預覽：只產生可下載的檔案（preview），不更新網站。公開儲存庫的預覽檔，其他登入 GitHub 的使用者也可能下載。
- 正式發布：更新網站，並將內容與 CHANGELOG.md 寫回儲存庫。

任一步驟失敗時，網站維持原版本。若網站已更新但記錄步驟失敗，請人工補記。

## 還原

在 `restore` 欄填入過去「發布手冊」的 commit 編號，選「正式發布」。

## 注意

- 本儲存庫與其歷史版本為公開資料。第 13 章（客服限定）、金鑰、未遮蔽個資的截圖不可放入。
- 只有手冊主頁第一個章標題之後的內容會發布；子頁面一律略過。
- 頁首的客服專線等資訊在 `site.json`，修改 Notion 時請一併確認。
