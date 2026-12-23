# 2026-12-23 — 偶爾失敗的前端測試：`AuthGate.test.tsx`（WMOM-20261223-09）

- **Issue**：WMOM-20261223-09（新開即完成）
- **分支**：`claude/blissful-fermi-3zsugx`（從 main `f4360e9`）
- **劉老師**：「修正一個偶爾會失敗的前端測試⋯⋯只改測試，不改 `AuthGate` 或 `useAuth`。」原因、要改的三行、怎麼驗收都已經查好、寫在交辦裡。
- **改動**：`frontend/components/__tests__/AuthGate.test.tsx`（三行＋一段說明）。功能沒有問題，程式沒有動。

## 1. 問題

main 在 `e974c05` 的 CI（2026-12-21，[run 50711965230](https://github.com/dofliu/windMindOM/actions/runs/50711965230)）前端失敗：1661 個測試裡 1 個，`登入之後才掛畫面；登出回登入頁、畫面卸載` 第 131 行
`expect(shellMounts).toBe(1)` 得到 0。之後前端一行都沒有動，`f4360e9` 的 CI 是過的——同一份程式有時過、有時不過。`claude/*` 的 PR 要 CI
全綠才會自動合併，碰到一次就擋住一個 PR。

## 2. 原因

測試裡代替 App 畫面的 `Shell` 在 `useEffect` 裡把 `shellMounts` 加一，而 `useEffect` 比畫面晚一步：React 提交畫面之後會先讓出、下一輪才跑
`useEffect`（`requestPaint` → 排程器一定讓出）；`findByTestId` 看到畫面之後只再等一個 `setTimeout(0)` 就回來。兩個誰先到沒有保證：

- 閒的機器：畫面提交之後 `useEffect` 約 0.15 ms 就跑，`findByTestId` 約 1.4 ms 才回來，幾乎都是次數先加上去。
- 忙的機器（同時 24 份）：7200 次裡有 79 次是 `findByTestId` 先回來，次數還是 0。

會碰到的是第 131 與 212 行——登入完成、存著的登入驗完，都是在 `act` 外面改狀態。第 221 行（換人之後等於 2）前面的 `act()` 會把
`useEffect` 跑完才回來，單獨不改也不會失敗；照交辦一起改，三個地方寫法一致。

## 3. 改了什麼

- 第 131、212、221 行：`expect(shellMounts).toBe(n)` → `await waitFor(() => expect(shellMounts).toBe(n))`。
- `Shell` 的說明加上為什麼要等。
- 檢查 `shellMounts` 等於 0 的三行沒有動：它們確認畫面從來沒掛上。

## 4. 驗證

| 檢查 | 改之前 | 改之後 |
|---|---|---|
| `useEffect` 固定晚 20 ms，跑 3 次 | 3 次都失敗，正好第 131、212 行 | 3 次都過 |
| 同樣的負載下混著跑：各 10 份程序，會出錯的兩個測試各重複 150 次 | 3000 次失敗 45 次（第 131、212 行） | 3000 次失敗 0 次 |
| 整個測試檔跑 160 次、同時 20 份（4 核） | 失敗 1 次（第 131 行） | 失敗 0 次 |

只看最後一列不夠：這台機器改之前 160 次也只失敗 1 次（劉老師那邊是 6 次），改之後 0 次可能只是運氣，所以加了前兩種。

- **`useEffect` 固定晚 20 ms**：暫存區的 vitest 設定，在 `setupFiles` 最前面多一個檔（不進 repo）。React 的排程器用 `setImmediate` 排下一輪，而且
  載入時就記下來，所以要排在最前面。之後懷疑別的測試有同樣的問題可以照做，每次都會重現，不用靠機器忙：

  ```ts
  const realSetTimeout = globalThis.setTimeout; // 先記住真的，不然用假計時器的測試會卡住
  globalThis.setImmediate = ((fn, ...args) => realSetTimeout(fn, 20, ...args)) as typeof setImmediate;
  ```

- **還抓得到真的錯**：在暫存區的複本裡改壞 `AuthGate`——換人時不重新掛上（拿掉 `key`）→ `expected 1 to be 2`；還在問要不要登入時就先掛畫面 →
  `expected 2 to be 1`；存著的登入沒驗過就掛畫面 → `expected 1 to be +0`。三種都失敗；第一種只有改過的那一行（換人之後等於 2）
  抓得到，後兩種沒改的幾行也抓得到。
- **CI 前端的三項**：`tsc --noEmit` 0、vitest 1661 passed（78 個檔）、build OK。後端沒有動、這次沒有跑，以 CI 為準。

## 5. 其他測試有沒有同樣的問題

沒有找到。用上面的設定（`useEffect` 固定晚 20 ms）跑整套前端：1661 個都過。

- 第一次跑有 70 個失敗，是設定寫錯：沒有先記住真的 `setTimeout`，用假計時器的三個檔（故障注入、設定、趨勢圖）裡的測試卡住。改好之後就過了。
- 兩次都多一個 `window is not defined`，各在不同的檔（`useCurrentUser`、`InventoryDetailDrawer`）：晚了 20 ms 的收尾工作落在測試環境拆掉之後。我判斷是
  人為延後造成的，正常跑的整套沒有這個錯，沒有處理。

## 6. 審查

`code-reviewer`（repo 的審查代理）看了整份 diff：0 個必須改、0 個建議改、1 個可以改——§4 原本寫改壞的前兩種「就是改過的那幾行抓到的」，第二種其實沒改的幾行
也抓得到，已改。它在自己的複本上重做了固定延後與改壞 `AuthGate` 的三種方式，結果相同；也沒有在同一個檔裡找到其他靠先後碰運氣的檢查。

## 7. 合併

- [PR 289](https://github.com/dofliu/windMindOM/pull/289) 第一次的 CI 全過（前端 1661、後端 3618 passed），但自動合併失敗：CI 跑的時候
  [PR 287](https://github.com/dofliu/windMindOM/pull/287)（WMOM-20261220-01）先合進 main，兩邊都改了 `ISSUES.md` 與 `STATUS.yaml`。把 main 合進來解掉。
- main 上這兩個檔在合併 PR 287 時兩邊都留了下來：`STATUS.yaml` 的 `last_updated`、`next_milestone`、`open`、`done` 各有兩份，`ISSUES.md` 的統計表有兩個 total
  （222、229，實際是 230）。一起合成一份，兩邊的內容都留著；逐條重新數：open 11 / in_progress 2 / deferred 2 / done 216 = 231。

## 8. 下次怎麼接手

這一項做完了，沒有要接的。
