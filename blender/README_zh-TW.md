# C 戶 v2：兩間浴室修正

上一版漏建廚房下方的公用浴室，並把主臥套衛入口錯開在南側、通往次臥。v2 已依原平面圖及使用者確認修正。

- **① 主臥套衛**：位於圖面上方主臥內；入口在西側（圖面左側），由主臥前室進入。南側與次臥之間為完整隔牆。
- **② 公用浴室**：位於廚房下方、原圖電梯上方。由廚房側向下進入，包含洗手台、馬桶、淋浴及外窗。
- IMG_3183 暫對應主臥套衛；IMG_3179 暫對應有窗的公用浴室。照片配置細節仍以實測核實。
- 補入第二間浴室後，重新按約 **21.4 坪（70.74 m²）**校正室內中心線投影面積，陽台另計。相較 v1，整體平面尺度約縮小 3%；層高維持估算 2.75 m。
- 活動家具省略；固定設備為估算示意。

## 在 Blender 查看

開啟 **C_Unit_RoomTour_v2.blend**（Blender 4.3 或更新版本）。

1. 預設 `03_PLAN_CHECK`：與原平面圖方向一致的俯視圖，藍色為主臥套衛、橘色為公用浴室；紅箭頭標示入口。
2. 上方 Scene 選單切換 `01_ROOM_TOUR`，滑鼠放在 3D 視窗，按數字鍵盤 **0**，再按 **Space** 播放 74 秒導覽。
3. `02_DOLLHOUSE`：拿掉天花板的鳥瞰。
4. 自由走動：先退出相機視圖，再選 **View > Navigation > Walk Navigation**（Shift + `），W/A/S/D 移動、滑鼠轉向、滾輪調速，左鍵結束或 Esc 取消。

無數字鍵盤時，以 **View > Cameras > Active Camera** 進入相機。

## 檢查結果

- 兩間浴室皆有地板、天花板、牆面、門洞、設備與靜態相機。
- 已檢查主臥套衛西側及公用浴室北側入口可通行。
- 已檢查主臥套衛南側誤設的門洞封閉。
- 74 秒動畫逐影格檢查相機與牆／柱的約 18 cm 間距，無碰撞。這不代表人體通行或法規檢核。
- 詳細結果見 `validation.json`。

尺寸仍屬推估；原上傳 MOV 超過工具 32 MiB 傳輸上限，未用於核對。原始參考照片保留於前版檔案包，本次不重複附入。

## 重新生成

腳本會覆寫模型，先備份手動修改版本。依序執行：

```sh
blender -b --factory-startup --python scripts/build_c_unit.py
blender -b C_Unit_RoomTour_v2.blend --python scripts/annotate_and_check.py
blender -b C_Unit_RoomTour_v2.blend --python scripts/finish_labels.py
```

標示圖生成使用 Noto Sans CJK 字體；標示已轉為網格，成品 .blend 不需另外安裝字體。
