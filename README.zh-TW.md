[English](README.md) · **繁體中文**

# mpv-adaptive-enhance

螢幕從 1080p144 換成 1440p180 之後，原本不花成本的著色器組合，播 1080p180 的檔案開始每秒掉 52 格，180 fps 的片庫實際上只播出約 60。成本跟「像素數乘上幀率」成正比，任何固定規則都沒辦法剛剛好。

這是一套 Windows 上的 [mpv](https://mpv.io) 設定，改成**每部影片邊播邊試**：用哪些放大或銳化著色器、補多少幀，串流則看連線實際撐得起哪個 YouTube 解析度。

![每幀 GPU 時間：不用著色器 0.84 ms、KrigBilateral 加 CAS 1.3 ms、ravu 1.8 ms、ArtCNN C4F16 4.5 ms、舊預設 C4F32 10.9 ms；180 Hz 的一次更新只有 5.56 ms](docs/img/shader-cost.png)

## 怎麼挑

每個檔案建一套階梯，由重到輕：

`RIFE → MVTools「flow」 → MVTools「block」 → 完整著色器 → 輕量 → 只做色度 → 什麼都不加`

補幀那幾階的目標是螢幕更新率除以 1、2、3、6，而且只帶色度重建，因為我要先保幀率、再談畫質。

```mermaid
flowchart TD
    O["開啟影片"] --> S["從沒失敗過的<br/>最高一階開始"]
    S --> P["播放，每 2 秒檢查"]
    P -->|"連續 2 次不合格"| D["降一階，<br/>記住 14 天"]
    D --> P
    P -->|"乾淨播滿 30 秒"| H["記住這一階撐得住"]
    H -->|"連續 3 個檔案"| U["下一個檔案<br/>往上試一階"]
```

掉格、延遲、時間點錯位、播放速度低於 92%、補幀輸出不到目標的 90%，或 GPU 時間塞不進一次更新，都算不合格。暫停、跳轉、緩衝停頓、拖拉視窗大小時不計。

上限除了按「來源加螢幕」記，也按類別（解析度與幀率區間）記，所以同類的新檔案一開始就落在對的地方。`Ctrl+Shift+r` 可以清掉。

### 「完整」和「輕量」兩階用的著色器

| 渲染比例 | 完整 | 輕量 |
|---|---|---|
| 放大 ≥ 1.6 倍 | CfL + ArtCNN C4F16 | CfL Lite + CAS-scaled |
| 放大 1.3–1.6 倍 | CfL + ravu-zoom-ar-r3 | CfL Lite + CAS-scaled |
| 1:1 | CfL + CAS | CfL Lite + CAS |
| 縮小 | KrigBilateral + adaptive-sharpen | 無 |

CfL 是「由亮度預測色度」。這張表是自動模式；`Alt+a`（動畫／3D）、`Alt+l`（實拍）、`Alt+g`（顆粒重）會換掉完整那一階的組合。

### 補幀

有兩種。**MVTools** 是在 CPU 上做的區塊比對，便宜。**RIFE** 是走 Vulkan 在 GPU 上跑的神經網路，畫質好但重很多。兩者都是 `auto`：先試 RIFE，撐不住就退掉。它啟動時會頓一下；介意的話按 `Ctrl+r` 切到關閉，或設 `adaptive_enhance-rife=off`。

![MVTools 在 Ryzen 7 7700 上：block 補到 90 fps 在 1080p 與 4K 都是全速；補到 180 fps 只有 1080p 可以；flow 補到 180 都不行](docs/img/interpolation.png)

### 串流

`ytdl-adaptive.lua` 的起因是某個晚上：背景在下載東西，17 Mbps 的 4K 串流只進來約 4.6 Mbps，mpv 每幾秒就緩衝一次，看起來像 YouTube 壞了。現在它從 30 分鐘內最後一次播得順的高度開始（沒有紀錄就用 2160），卡住就在原位置降一級重載，緩衝滿一分鐘就往上試一級。串流開不起來時，改用其他 YouTube 播放客戶端重試。

## 需求

- 64 位元 Windows 10/11，要有 `winget`（沒有這個指令就到 Microsoft Store 裝「應用程式安裝程式」）
- 顯示卡有最新的 Vulkan 驅動
- 安裝時要能上網，磁碟約 300 MB
- 不需要系統管理員帳號；安裝 mpv 時 Windows 可能跳一次權限詢問

**只在一台機器上測過：** RX 9070 XT、Ryzen 7 7700、2560x1440 180 Hz。階梯理論上會適應較慢的硬體，但 NVIDIA、Intel 和其他螢幕都沒試過，剛開始學習時可能會卡幾下。歡迎回報。

## 安裝

1. 下載這個 repo（**Code → Download ZIP**）並解壓縮。
2. 在資料夾空白處按右鍵，選**在終端機中開啟**，執行：

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. 登出 Windows 再登入一次，mpv 才看得到新的 PATH。

安裝程式會：

- 用 `winget` 安裝 mpv（shinchiro 版本）、yt-dlp、Deno、Python 3.13，已經有的跳過
- 用 `pip` 安裝 VapourSynth 並向 mpv 註冊
- 下載 MVTools、RIFE 和著色器
- 把 `mpv.conf`、`input.conf`、腳本和 `.vpy` 寫到 `%APPDATA%\mpv`（舊的 `.conf` 先搬到 `backup-<日期>\`）
- 有裝 [mpv.net](https://github.com/mpvnet-player/mpv.net) 就一起設定，但那邊關掉 RIFE
- 建立 **Play in mpv** 桌面捷徑

選項：`-SkipRife`、`-NoShortcut`、`-MvtoolsDll <路徑>`。重跑一次就是原地更新。

## 使用

本機檔案照常用 mpv 開。YouTube 等網站：複製連結，雙擊 **Play in mpv**（把檔案拖到上面也行）。新類型的影片在前 15–40 秒測量期間可能頓一兩下。

| 按鍵 | 動作 |
|---|---|
| `Tab` | 選單：影片類型、等級、補幀、RIFE、串流畫質 |
| `` ` `` | 即時狀態：目前階級、掉格、渲染時間 |
| `Ctrl+i` / `Ctrl+Shift+i` | 一行狀態／目前的著色器 |
| `Alt+a` / `Alt+l` / `Alt+g` / `Alt+u` | 動畫／實拍／顆粒／回到自動 |
| `Ctrl+r` | RIFE：off → auto → on |
| `Ctrl+s` | 全部增強關掉再打開，用來對照 |
| `Ctrl+Shift+r` | 忘掉學到的上限 |
| `Ctrl+1` / `Ctrl+2` | 串流最高到 4K／最高 1080p30，留空間給 RIFE |
| `Alt+0` … `Alt+6` | 手動著色器預設（到按 `Alt+u` 為止） |
| `Ctrl+d` / `Ctrl+p` | 去色帶／mpv 內建統計頁 |

### 選項

寫在 `%APPDATA%\mpv\mpv.conf`，例如 `script-opts-append=adaptive_enhance-mv=off`。

| 選項 | 可用值 | 預設 |
|---|---|---|
| `adaptive_enhance-mv` | `auto`、`off` | `auto` |
| `adaptive_enhance-rife` | `off`、`auto`、`on`（`on` 無視學到的 RIFE 上限） | `auto` |
| `adaptive_enhance-content` | `auto`、`anime`、`live`、`grainy` | `auto` |
| `adaptive_enhance-resync_seek` | `yes`：每次換階 1.5 秒後做一次零長度跳轉，給只在跳轉時重新同步的裝置播放器用 | `no` |
| `adaptive_enhance-skip_top` | 永遠不用最重的 N 階（最後一階保留） | `0` |
| `ytdl_adaptive-reload` | `no`：播放中不換解析度 | `yes` |
| `ytdl_adaptive-fallback_clients` | 用 `+` 串起的 YouTube 客戶端 | `web_embedded+tv+mweb` |

## 著色器畫質

以 4K 母片縮出的 1440p 畫面當基準，單一暫停畫格的 PSNR（dB），依序為 3D 算圖／2D 動畫／實拍：

| 組合 | 1080p→1440p | 720p→1440p |
|---|---|---|
| CfL + ArtCNN C4F16 | 32.79 / 45.63 / 46.49 | 32.31 / 42.27 / 43.85 |
| CfL + ravu-zoom-ar-r3 | 32.71 / 46.86 / 46.64 | 32.06 / 42.07 / 44.13 |
| KrigBilateral + CAS-scaled | 32.69 / 45.21 / 46.10 | 31.79 / 39.13 / 43.59 |

這張表參考就好：每類內容只量一格，基準圖是用 Lanczos 縮小的（偏柔的放大演算法比較吃香，有銳化的會吃虧），差 0.1–0.3 dB 只能算誤差，差很多的才能當真：FSR 和 NIS 在 2D 動畫那格低了 3–8 dB（另外兩格是 0.1–2.5 dB），所以淘汰；ArtCNN C4F32 吃的效能是 C4F16 的兩倍多，畫質卻一樣。要認真比得用多格畫面、無損來源和 SSIMULACRA2 或 VMAF。

## 疑難排解

| 症狀 | 原因／處理 |
|---|---|
| 開影片約 3 秒後 mpv 直接關閉、沒有錯誤訊息 | PATH 裡還沒有 VapourSynth。登出再登入；仍然一樣就重跑安裝程式。 |
| mpv.net 卡在「vapoursynth initializing」 | RIFE 外掛在 mpv.net 裡會卡死。要用 RIFE 就用 `mpv.exe`（捷徑開的就是它）。 |
| 由其他程式（funscript 或裝置播放器）控制的 mpv 對不上時間 | 只針對那個實例，在它的 `mpv.conf` 加 `script-opts-append=adaptive_enhance-mv=off`、`…adaptive_enhance-rife=off`、`…adaptive_enhance-resync_seek=yes`。著色器不影響時間。 |
| YouTube 出現 HTTP 403 或「no video formats」 | yt-dlp 太舊：`winget upgrade yt-dlp.yt-dlp`。 |
| 檔案開頭幾秒卡頓 | 階梯還在收斂。 |
| 畫面看起來沒差 | 按 `` ` ``。清晰來源 1:1 播放時本來就沒多少可改善；用 `Ctrl+s` 對照。 |
| 「could not download mvtools.dll」 | 沒網路或有代理。重試，或用 [`third_party/mvtools`](third_party/mvtools) 自己編，再加 `-MvtoolsDll <路徑>`。 |
| VapourSynth 有沒有裝好 | `py -3.13 -m vapoursynth check-env` 每行都應顯示「this installation」；`py -3.13 -c "import vapoursynth as vs; print(vs.core.mv, vs.core.rife)"` 應印出兩個外掛。 |
| 想找回舊設定 | `%APPDATA%\mpv\backup-<日期>\` |
| 畫面黑掉幾秒（顯示卡驅動重置） | 遇過一次，檔案是 AV1 1080p180，重試 5 次沒重現。再發生就設 `hwdec=d3d11va-copy`。單純的 `d3d11va` 配 `gpu-api=vulkan` 不會動：mpv 會默默改用軟體解碼。 |

## 解除安裝

刪掉：

- `%APPDATA%\mpv\mpv.conf`、`input.conf`，以及 `scripts-adaptive`、`vs`、`shaders` 資料夾（再從 `backup-<日期>\` 還原）
- 有 mpv.net 的話，`%APPDATA%\mpv.net\` 裡同名的兩個 `.conf`
- `%LOCALAPPDATA%\mpv-adaptive-enhance` 和桌面捷徑
- 學到的資料：`%APPDATA%\mpv\adaptive-cache.json`、`ytdl-adaptive.json`

程式本身：`winget uninstall shinchiro.mpv`（`yt-dlp.yt-dlp`、`DenoLand.Deno` 和 Python 用不到也可移除），以及 `py -3.13 -m pip uninstall vapoursynth`。安裝程式可能把 Python 和 VapourSynth 資料夾加進了使用者 PATH。

## 授權

本 repo 自己的檔案採 [MIT](LICENSE)；[`third_party/mvtools`](third_party/mvtools) 裡兩個 MVTools 修補例外，和 MVTools 一樣採 GPL-2.0。下列元件不在原始碼裡，由安裝程式下載。

| 元件 | 作者 | 授權 |
|---|---|---|
| [mpv](https://mpv.io)（shinchiro 版本） | mpv developers | GPL-2.0+ / LGPL-2.1+ |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | yt-dlp contributors | Unlicense |
| [VapourSynth](https://github.com/vapoursynth/vapoursynth) | Fredrik Mellbin | LGPL-2.1 |
| [vapoursynth-mvtools](https://github.com/dubhater/vapoursynth-mvtools) v29_2（含 [`third_party/mvtools`](third_party/mvtools) 裡對它的兩個修補） | dubhater et al. | GPL-2.0 |
| [VapourSynth-RIFE-ncnn-Vulkan](https://github.com/styler00dollar/VapourSynth-RIFE-ncnn-Vulkan) r9_mod_v33 + rife-v4.6 模型 | HolyWu, styler00dollar；RIFE 為 hzwer | MIT |
| [KrigBilateral](https://gist.github.com/igv/a015fc885d5c22e6891820ad89555637) | igv | LGPL-3.0 |
| [adaptive-sharpen](https://gist.github.com/igv/8a77e4eb8276753b54bb94c1c50c317e) | bacondither（移植：igv） | BSD-2-Clause |
| [CAS / CAS-scaled](https://gist.github.com/agyild/bbb4e58298b2f86aa24da3032a0d2ee6) | AMD（移植：agyild） | MIT |
| [CfL_Prediction](https://github.com/Artoriuz/glsl-chroma-from-luma-prediction) | Artoriuz | MIT |
| [ArtCNN](https://github.com/Artoriuz/ArtCNN) | Artoriuz, Kacper Michajłow | MIT |
| [ravu-zoom-ar-r3](https://github.com/bjin/mpv-prescalers) | bjin | LGPL-3.0 |

**mvtools.dll** 附在本 repo 的 releases，由 [GitHub Actions](.github/workflows/mvtools.yml) 用上游 v29_2 加上 [`third_party/mvtools`](third_party/mvtools) 裡兩個只影響編譯的修補（靜態連結和一個 mingw 編譯錯誤）建置，授權跟上游一樣是 GPL-2.0。上游在 GitHub releases 上最後一個有 Windows 下載檔的版本是 v24，現在的 VapourSynth 拒絕載入。PyPI 上有較新版 `vapoursynth-mvtools` 的 Windows wheel；安裝程式沒有用它，我也沒試過。

沒有用 SVP 的 svpflow 函式庫：在 Windows 上它需要 SVP Manager，而那是付費軟體。
