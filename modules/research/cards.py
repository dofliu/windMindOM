"""題目卡的清單。

一張卡要過檢查才標它宣稱的等級：

1. 比較的兩組條件相同（或只差一點點）時，差異要接近 0；
2. 有公布值的例子算得出來，而且和第二個引擎比對得上——沒有對過公布值的卡標「教學用」。

檢查的結果跟著程式指紋與引擎版本走（``service``）：換了任何一個都要重新檢查，沒過就不標。

``resolve`` 把使用者填的變成完整的輸入（座標、整條曲線、風的統計都抄一份進去），``compute`` 只看這份輸入——之後參考資料或
風場座標改了，舊的紀錄照樣重跑得出同一個結果。
"""

from __future__ import annotations

from typing import Dict

from modules.research.card import Card
from modules.research.wake_card import WAKE_CARD
from modules.research.yaw_card import YAW_CARD

CARDS: Dict[str, Card] = {card.id: card for card in (WAKE_CARD, YAW_CARD)}
