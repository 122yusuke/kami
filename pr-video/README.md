# GANMA × PEACH オープニングムービー（30秒）

海外フェス／クラブのLEDスクリーンでも使える、GANMA × PEACH セット出演用の派手なオープニングPR動画です。
映像も音もすべてこのリポジトリのスクリプトで生成しているので、写真や文字を差し替えて何度でも作り直せます。

## 納品ファイル（`output/`）

| ファイル | 用途 |
|---|---|
| `GANMA_PEACH_opening_1920x1080_sound.mp4` | 横型 16:9・音あり（LEDスクリーン／YouTube） |
| `GANMA_PEACH_opening_1920x1080_nosound.mp4` | 横型 16:9・音なし（DJの曲に被せる時用。音声トラックなし） |
| `GANMA_PEACH_opening_1080x1920_sound.mp4` | 縦型 9:16・音あり（Reels / TikTok / ストーリーズ） |
| `GANMA_PEACH_opening_1080x1920_nosound.mp4` | 縦型 9:16・音なし |
| `soundtrack.wav` | BGM単体（48kHz / 24bit） |

H.264 / 30fps / 30.0秒。音声は AAC 320kbps、ラウドネス約 -12 LUFS、トゥルーピーク -1.5 dBTP 以下。

## 構成（128BPM・16小節＝ぴったり30秒）

2人一緒の写真（プレスキットの GANMA&PEACH 3枚）を全編に使っています。フライヤーは額縁パネルとしてだけ使っています。

| 秒 | 内容 |
|---|---|
| 0.00–3.75 | イントロ：2人のシルエット（椅子のショット2種）の上に「TWO ENERGIES / ONE STAGE」 |
| 3.75–7.50 | **GANMA** 登場（公式ロゴ、シアン） |
| 7.50–11.25 | **PEACH** 登場（公式ロゴ、ピンク） |
| 11.25–13.13 | **フォトウォール**：スネアが鳴るたびに写真パネル（2ショット中心）が1枚ずつ追加 → GANMA × PEACH ロゴ |
| 13.13–14.53 | カウントダウン「3・2・1」：1カウントごとに違う2ショット |
| 14.53–15.00 | 暗転（ドロップ直前の溜め） |
| 15.00–18.75 | **ドロップ**：立ちの2ショット＋ロゴ、レーザー／ストロボ |
| 18.75–22.50 | 1拍ごとの高速カット：2ショット → GANMA → 2ショット → PEACH → 2人並び（衣装違い2種） → 顔アップの2ショット |
| 22.50–26.25 | 椅子の2ショット＋左右に写真パネル、スクロール帯 |
| 26.25–30.00 | アウトロ：2人（プレスキット写真）の上に「GANMA × PEACH / SPECIAL DJ SET」ロゴ |

映像のフラッシュ・ズーム・カットは、すべてキックやインパクト音のタイミング（`src/timeline.py`）に合わせてあります。

## 神聖×フェス版のBGM（比較用3曲）

`src/music.py` で、著作権の切れたクラシック曲をもとに、同じ30秒・128BPMのタイミングで3曲を生成します（録音素材は使わず、すべてシンセで演奏）。

| ファイル | 原曲 | 雰囲気 |
|---|---|---|
| `GANMA_PEACH_opening_1920x1080_canon.mp4` | パッヘルベル「カノン」 | オルガン・聖歌隊・鐘 → ビッグルームEDM |
| `GANMA_PEACH_opening_1920x1080_toccata.mp4` | バッハ「トッカータとフーガ ニ短調」 | 大聖堂オルガン → ハードなダンスビート |
| `GANMA_PEACH_opening_1920x1080_hallelujah.mp4` | ヘンデル「ハレルヤ」 | 聖歌隊＋ブラスのファンファーレ → フェスEDM |

```bash
python3 src/music.py            # 3曲とも → output/soundtrack_<名前>.wav
python3 src/music.py canon      # 1曲だけ
```


### カノンの近未来アレンジ（3パターン）

神聖演出版の映像と組み合わせています。

| ファイル | アレンジ |
|---|---|
| `GANMA_PEACH_opening_1920x1080_canon_trance.mp4` | A. サイバー・トランス（16分の疾走ベース、ゲートパッド、ディレイが響くリード） |
| `GANMA_PEACH_opening_1920x1080_canon_future.mp4` | B. フューチャーベース（しゃくり上がって揺れるコード、声ネタ風メロディ） |
| `GANMA_PEACH_opening_1920x1080_canon_cyber.mp4` | C. サイバーパンク（リースベース、16分アルペジオ、ビットクラッシュのリード、グリッチ） |

```bash
python3 src/music.py canon_trance canon_future canon_cyber
```

## BGMについて

`src/audio.py` が numpy でゼロから合成したオリジナルのビッグルームEDMです（サンプル・既存曲は不使用）。
そのため著作権の心配なくSNSやイベントで使えます。

## 作り直し方

```bash
pip install rembg onnxruntime pillow numpy scipy
python3 src/make_cutouts.py          # 写真から人物を切り抜き → assets/cutouts/（BiRefNet、1枚約1分）
python3 src/audio.py                 # BGM生成 → output/soundtrack.wav
python3 src/render.py                # 16:9 を書き出し（音あり／音なし）
python3 src/render.py --vertical     # 9:16 を書き出し
python3 src/render.py --preview 15.2 # 指定秒の静止画だけ確認
```

### 使用素材（プレスキットより）

`assets/source/presskit/` に、プレスキットから選んだ写真（長辺3200pxに縮小）を入れています。

| ファイル | 元ファイル | 使用箇所 |
|---|---|---|
| `ganma_main.jpg` | GANMA artistphoto 2026(1) | GANMA登場・高速カット |
| `ganma_alt.jpg` | GANMA artistphoto 2025(1) | 高速カット・フォトウォール |
| `peach_main.jpg` | PEACH_pic① | PEACH登場・高速カット |
| `peach_alt.jpg` | PEACH_pic② | 高速カット・フォトウォール |
| `duo1.jpg` | GANMA&PEACH(1) | ドロップ前半・「3」・顔アップ・パネル |
| `duo2.jpg` | GANMA&PEACH(2) | イントロ・「2」・高速カット・パネル |
| `duo3.jpg` | GANMA&PEACH(3) | イントロ・「1」・ドロップ後半・パネル |
| （フライヤー） | poster_club19_20261113.jpg | フォトウォールのパネル（切り抜きはしていません） |

フォトウォールのパネルの並びは、`src/render.py` の `WALL_169` / `WALL_916` で変えられます。高速カットの順番は `CUT_SEQ` で変えられます。

名前の表示には公式ロゴ（`assets/logos/`）を使っています。GANMA は `Logo_ganma_crack_bk.png`、PEACH は PEACH_logo（黒地版）を白抜きにしたものです。

写真を変えたい場合は、`assets/source/presskit/` の同じ名前のファイルを差し替えてから、次を実行してください。

```bash
python3 src/make_cutouts.py peach    # 1枚だけ作り直す場合は名前を指定
python3 src/render.py && python3 src/render.py --vertical
```

全身写真は、`src/make_cutouts.py` の `PRESSKIT` の数値（人物の上から何割を使うか）で膝上くらいにトリミングしています。
フライヤーから切り抜く旧方式は `python3 src/make_cutouts.py --poster` で使えます。

### 文字の変更

`src/render.py` の冒頭で変更できます：`TXT_INTRO`、`TXT_SUB`（"SPECIAL DJ SET"）、`NAME_A` / `NAME_B`（スクロール帯の文字）、カラー（`CYAN` / `PINK`）。ロゴ2つの大きさのバランスは `LOGO_SCALE` で調整できます。

## 切り抜きについて

人物の切り抜きには高精度AI「BiRefNet」（`birefnet-general`）を使っています。髪の毛の輪郭まで自然に抜けます。初回は約1GBのモデルをダウンロードします。軽い旧モデルを使う場合は `--fast` を付けてください。

## フォント

Orbitron / Anton / Russo One / Bebas Neue（いずれも SIL Open Font License、Google Fonts）。
