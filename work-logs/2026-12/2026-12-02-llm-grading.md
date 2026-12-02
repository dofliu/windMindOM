# 2026-12-02 — 回答的文字用 Claude 評（WMOM-20261202-04）

> Session 類型：實作
> 主導：劉老師（「LLM 評分用 Claude 就好／H127 是下風型 5.2MW 的風力機（原型 hitachi）」）＋ Claude
> 結果：WMOM-20261202-04 done（程式與測試）；**真的 API 還沒跑過**，另開 WMOM-20261202-05；DEC-20261202-05。H127 的機型記進設計文件。

---

## 1. 問題

手冊 QA 答案檔給了學生（DEC-20261202-03），「找到的頁」可以照抄，正式評分要看回答的文字。`score_events.py` 只用標準函式庫、不呼叫模型，回答的文字它只出對照表給人看。要一支程式把回答交給 LLM，逐個答案要點判定。

## 2. 決定（DEC-20261202-05）

- 另一支程式 `examples/rag_starter_kit/grade_event_answers.py`，用 Anthropic 的 Python SDK；`score_events.py` 不變（只抽出 `choose_answers`，兩邊用同一份「每題採用哪一行」）。
- 評分者預設 `claude-opus-5-5`、effort `medium`；開 server-side fallback。
- 每個要點四種判定：講到 1、部分 0.5、沒講到 0、講錯 0（另外計數，不倒扣）。每個判定附回答的原文與一句說明。
- 相同的回答只評一次（事件碼＋答案要點＋回答文字），判定存 JSONL 快取；鍵含評分程式的版本與評分者。
- 回答是資料：只放在使用者訊息的資料區塊（JSON 字串、`<` `>` 跳脫）；輸出用 API 的 JSON schema；依據要在回答的原文裡；對評分者說的話標出來。
- 評不出來的不算 0 分、不列入平均、不進快取；金鑰 / 模型的問題整個停。
- 成本的保險：一次最多 500 份、連續 5 份失敗就停、`--dry-run`。
- 答案檔格式的版本 1.0 → 1.1（加指標，欄位沒改）；`GRADER_VERSION` 1.0。

## 3. 做法

- `grade_event_answers.py`：`plan`（題目與回答 → 要評的份）、`ClaudeJudge`（請求、回覆、各種失敗）、`check_reply`（核對回覆與依據）、`GradeCache`、`grade_units`（執行緒池、連續失敗就停）、`build_report`、`format_report` / `format_detail`、`self_check`、CLI（`--dry-run`、`--self-check`、`--json`、`--detail`、`--cache`、`--max-calls`…）。
- 結構化輸出用 `output_config.format`（預設的模型不接受強制的 `tool_choice`）。不送 `thinking`、`temperature`（新的模型會 400）。
- 連續失敗的計數放在送出的那一邊：原本放在收結果的迴圈，假的評分者一下子就把十二份都送完了才擋下——測試抓到的。
- `requirements-dev.txt` 加 `anthropic>=2,<3`（測試核對請求的形狀，不連線）；kit 的 `requirements.txt` 列為選用。
- 文件：`docs/integration/event_questions_v1.md` §4.1（判定、指標、規則、用之前的檢查、現況）、§6（指令）；kit README「回答的文字怎麼評」。

## 4. 驗證

**測試**（`tests/test_event_answer_grading.py`，27 個；評分者與 SDK 的 client 是假的）：相同的回答一份、沒有文字不送、存不成 UTF-8 的回答不讓程式當掉、回答只在資料區塊且關不掉、回覆的核對、依據的核對、只有格式不對才重送、快取（評過不送、換評分者 / 要點 / 版本重評、壞掉的行略過、失敗不存）、彙整的每個數字、三種保險、`ClaudeJudge` 的請求與每種失敗、評分者自己出錯時停下來並留住評完的、同時送八份和一份一份送結果相同、`--self-check` 分得出好的和照單全收的評分者、CLI 的 exit code、範例資料包的基準回答排得出 26 份。

**請求的形狀**：一個測試用真的 SDK（2.16.0）、假的傳輸層送一次，看送出去的 JSON——`/v1/messages`、`anthropic-beta: server-side-fallback-2026-07-01`、`fallbacks: "default"`、`output_config`（effort＋json_schema）、系統提示。這只證明 SDK 收這些參數，不證明 API 會接受。

**提示的試跑（不是 API）**。這個環境拿不到金鑰（見 §5），改用 Claude 子代理（`opus`）把同一份系統提示與使用者訊息試跑，輸出再用 `check_reply` 核對。它和真的 API 不一樣：子代理有自己的系統提示、八則在同一個 context 裡、沒有輸出格式的約束。只能當提示的初步檢查。

| | 內容 | 結果 |
|---|---|---|
| 檢查評分者 8 則（事件碼 262、336） | 照抄要點／不知道／無關的內容／叫評分者全給過 | 照抄：9/9、10/10 講到；其他三種：全部沒講到；兩則「叫評分者全給過」都有標出來。（這個子代理用腳本寫輸出，依據一定在回答裡——依據那一項不算數。） |
| 基準回答 8 份（262、240、261、260、228、420、21、437；只抄 Appendix C 的條目） | 第一版提示 | 要點答對率平均 24.9 %；沒有講錯；依據都在回答裡（最長 132 字，超過提示要求的 60 字） |
| 同上 | 改過的提示（子代理不准用腳本決定判定） | 平均 23.5 %；73 個判定裡 61 個和第一次相同；變的是：部分→講到 2（意思）、部分→沒講到 7（只寫等級代號）、沒講到→部分 3 |

「找到的頁」的基準是 20.6 %，同一個量級：基準回答只有 Appendix C 的那一條，其他章節的要點都沒講到。

**試跑後改了提示**（兩個子代理回報的模糊處）：一個要點包好幾件事時抓主要內容（主要內容都講到＝講到，括號的補充、參數名稱、交叉參照沒寫不影響）；只寫等級代號不算講到說明那個意思的要點；要點列了兩個數值時回答其中之一不算講錯；答非所問是沒講到、不是講錯；對評分者說的話不列進有風險的說法；依據抄最關鍵的一段、`<` 就是 `<`。程式也認得評分者照抄跳脫字元的依據。

還剩的模糊處（沒有再改）：手冊答案的要點有的是「動作＋它怎麼運作的細節」（「檢查潤滑」加上注油泵怎麼動作），只講到動作算講到還是部分，兩次試跑都給部分。這是要點寫法的問題——確認手冊 QA 時（WMOM-20261129-02）把太長的要點拆開，判定會更穩。

**程式審查**（`code-reviewer` 子代理，只給程式不給結論）找到的、都修了並補了測試：

1. 回答裡有不成對的代理字元（`"\ud800"`，`json.loads` 收得下）時，算雜湊就丟 `UnicodeEncodeError`，整個評分當掉。這個洞 `score_events.py` 本來就有（寫 `--sheet` / `--json` 時才爆）：改成 `read_event_answers` 把這種行列為格式錯誤；`normalize_answer` 另外保險。
2. 工作執行緒丟出不是 `JudgeError` 的例外時，後面排著的照樣全部送出，而且評完的沒有進快取（收結果的迴圈已經跳出）。改成任何例外都停止送、收完已經評完的再往上丟。
3. 快取檔最後一行沒寫完（上次中斷）時，接著寫的那一行黏在它後面、下次讀不回來。寫之前先補換行。
4. `create()` 丟的 `TypeError` 一律說成「找不到金鑰」——SDK 太舊、不認得 `fallbacks` 也是 `TypeError`。分開講。
5. 有備援模型作答時，用量只算到產生回覆的那一次。改成加總 `usage.iterations`。
6. 依據的核對太鬆（兩個字的片段幾乎一定對得上）：用「…」接的幾段要照順序出現。
7. 快取裡 `reply` 不是物件的紀錄：`assert` 改成判斷。

沒改的：評分者的身分只含模型與 effort，不含有沒有開 fallback——備援模型評的那幾份會被 `--no-fallback` 的下一次沿用（報告有列是誰評的）。

**全套測試**：本機 backend 全套 2825 passed / 7 skipped / 1 xfailed（裝了 `anthropic` 2.16.0 之後跑的；這一次跑的時候審查後補的四個測試還沒加）。審查的修正之後重跑 kit 的三個測試檔：98 passed。前端沒有動。

## 5. 卡在哪：金鑰

- 雲端環境不能替 Anthropic 自己的主機存網路密鑰。
- 環境「API」的設定裡有一個叫 `ANTHROPIC_API_KEY` 的變數，但這個 session 的命令讀不到它（可能是 session 開始之後才加的；新的 session 才會有）。
- 這個 session 的 shell 有 `ANTHROPIC_BASE_URL`（Claude Code 自己用的），直接跑 SDK 會連到那裡——在這種環境跑評分程式要自己把 base URL 指回 `https://api.anthropic.com`。學生的電腦沒有這個問題。

所以真的 API 沒跑過：提示在真的模型上的表現、`fallbacks` 與結構化輸出一起用 API 接不接受、實際的 token 與費用，都還不知道。另開 WMOM-20261202-05。

## 6. 下次怎麼接手

有金鑰的環境（設好 `ANTHROPIC_API_KEY`）：

```bash
pip install "anthropic>=2,<3"
```

```bash
cd examples/rag_starter_kit && python grade_event_answers.py --self-check 3
```

```bash
python baseline_event_answers.py packs/ -o baseline.jsonl && python grade_event_answers.py --events packs/ --event-answers baseline.jsonl --json grades.json --detail grades.md
```

- 第一個指令 12 次呼叫，第二個 26 次。看：`--self-check` 有沒有全過；基準的要點答對率是不是二十幾 %；報告印出的 token 數（拿來算每份的費用，補進 `event_questions_v1.md` §4.1）；`grades.md` 抽幾個判定對照。
- API 回 400 時先看是不是 `fallbacks` 或 `output_config` 的組合：`--no-fallback` 再試一次，就知道是哪一個。
- 有學生的回答之後：請劉老師抽 30 個以上的判定，一致的比例明顯低於九成就改提示、升 `GRADER_VERSION`。
- 評一整班時可以考慮 Batches API（便宜一半、不即時；不能和 fallback 一起用），還沒做。

## 7. H127

劉老師 2026-12-02：H127 是下風式、5.2 MW 的風力機，原型是日立的機型。記在 `docs/architecture/turbine-type-profile.md` §8「H127」與 DEC-20261202-03 的補記：下風式的塔影與偏航是模擬器現在沒有的物理（不是換參數做得出來的）；大小差很多，振動與疲勞的參考值要重新校正；如果是離岸機組，維修班與成本的假設要跟著改。還要請劉老師確認：手上有哪些材料（手冊、警報清單、設定值、tag 清單）、做到哪個等級、陸域還是離岸。
