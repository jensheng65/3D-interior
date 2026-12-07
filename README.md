# C 戶 3D 室內空間漫遊（兩間浴室修正版）

線上預覽（GitHub Pages）：**https://jensheng65.github.io/3D-interior/**

## 功能特色

- **視角 `1`｜第一人稱視角（FPS 室內走動）**：`1.62m` 真人眼高、`W/A/S/D` 或方向鍵室內移動、`Shift` 快走、滑鼠拖曳或鎖定準星環顧四周。
- **視角 `2`｜第三人稱視角（魔獸世界跟隨模式）**：3D 人物擺臂邁步動畫、左鍵拖曳環繞觀察人物、右鍵拖曳同步轉向、滾輪縮放距離，並支援室內防穿牆鏡頭自動拉近。
- **視角 `3`｜俯瞰全室格局（平面鳥瞰）**：自動隱藏天花板與門楣，完整俯視約 21.4 坪室內格局與兩間修正後浴室（① 主臥套衛西側入口、② 公用浴室廚房南側入口），並自動鎖定人物移動。

## 本機開發與建置

```bash
npm install
npm run dev
```

若需重新從 Blender 模型匯出 `.glb` 與導航碰撞資料：

```bash
blender -b blender/C_Unit_RoomTour_v2.blend --python blender/export_web_assets.py
```
