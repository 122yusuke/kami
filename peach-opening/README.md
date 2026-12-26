# PEACH — THE GROOVE（クラブ用オープニングムービー）

60秒 / 1920×1080 / 60fps / 128 BPM・32小節。画面全体を1本のレコードの溝として描き、線の太さだけで本人とロゴを浮かび上がらせます。
溝の揺れは、流れている音楽の波形そのものです。**素材は公式写真とロゴだけで、ビデオ映像（アニメ・実写とも）は使っていません。**

```bash
python3 groove/music.py work/groove.wav                              # 音楽（すべて合成、声なし）
python3 groove/groove.py work work/groove.wav out.mp4                # 本編（--from / --to で分割可）
python3 groove/groove.py work work/groove.wav s.jpg --size 640x360 --sheet 5,20,31,43,54   # 静止画で確認
```

`work/` の切り抜き写真・ロゴ・書体は、下の旧版の `build.sh` が用意するものと同じです。

---

# 旧版：OPEN YOUR EYES（不採用。実写クリップを使用）

60秒 / 1920×1080 / 60fps / 150 BPM。DJ PEACH のプレスキットだけを素材に、映像も音楽もコードから生成します。

## 使った素材・使っていない素材

| | ファイル |
|---|---|
| 使用 | アーティスト写真（9点を切り抜き）、`PEACH_logo.ai`（立体化）、`INTRO①_PEACH.mp4` と `PEACH_VJ映像⑤.mov` の実写・抽象カット |
| **不使用（アニメ／CGキャラクター）** | `イントロ②_PEACH.mp4`、`PEACH_VJ映像④.mp4` |

受賞歴・出演国の文字は `PEACH_Profile.pdf` の記載だけを使っています。

## 構成（1拍 = 0.4秒、カットはすべて拍に一致）

| 秒 | 内容 |
|---|---|
| 0.0 | まぶたの隙間 → OPEN / YOUR / EYES → 瞳の中へ |
| 6.4 | 光のゲートが1本ずつ点灯、奥に PEACH のシルエット |
| 12.8 | 受賞歴 3カット |
| 17.6 | 出演国 |
| 22.4 | 加速トンネル → 28.0 無音に近い一瞬、本人の目が開く |
| 28.8 | DROP 1：立体ロゴ、本人、ライブ映像、LEDスラブ、P-E-A-C-H |
| 41.6 | ブレイク：本人のクローズアップ → 上昇 |
| 48.0 | DROP 2：ロゴ＋本人、三面、ライブ、5人の並び、連打 |
| 57.6 | ロゴ → まぶたが閉じて暗転 |

## 作り直し方

```bash
pip install -r requirements.txt          # ほかに ffmpeg と Mesa EGL（libegl1 libgl1-mesa-dri）が必要
python3 src/fetch_kit.py <DriveフォルダID> kit
./build.sh kit work                      # 完成品は work/out/ に出力
```

- 文字・カット：`src/film.py`　／　拍と区切り：`src/timeline.py`　／　音楽：`src/audio.py`　／　質感・光：`src/gfx.py`
- 途中確認：`cd src && python3 render.py ../work sheet.jpg --size 480x270 --sheet 24`
- 点滅の検査：`cd src && python3 flashcheck.py <動画>`

## 上映時の注意

強い光の点滅を含みます。画面全体では毎秒3回以下に抑えていますが、画面の一部では毎秒5回程度になる区間があります（12.8〜28秒、33.6〜35.2秒、38.4〜40秒）。会場での事前告知をおすすめします。

## 権利

プレスキットの写真・映像・ロゴはこのリポジトリに含めていません。音楽は自作の合成音、声は LJSpeech（パブリックドメイン）で学習した音声合成です。書体は Archivo と JetBrains Mono（SIL OFL）です。

## Three more films (`trio/`)

Three 60-second openings, each its own world. Stills and the logo only: no video footage.

| film | look | music |
|---|---|---|
| `paper.py` PAPER CUT | cut-paper collage moved by hand, 12 poses a second | 120 BPM disco house |
| `sea.py` PEACH SEA | a 3D sea from dawn to night, giant letters and portraits | 128 BPM melodic techno |
| `blossom.py` BLOSSOM | 300,000 peach petals that keep turning into her and her name | 144 BPM trance with koto and drums |

    python3 trio/tracks.py paper work/paper.wav
    python3 trio/paper.py work paper.mp4                       # --from / --to render a part, --sheet 1,2,3 a contact sheet

`work` is the assets folder that `build.sh` prepares. `sea.py` and `blossom.py` are slow on a CPU: render parts side by side with `LP_NUM_THREADS=1`.

## Three glossier films (`glam/`)

The photographs lead, large and lit. Again stills and the logo only.

| film | look | music |
|---|---|---|
| `gold.py` LIQUID GOLD | molten rose gold pours, sets into the name and uncovers her | 124 BPM deep house |
| `neon.py` NEON | bent glass tubes draw a peach, then her, and their light finds the photograph | 132 BPM electro |
| `cover.py` COVER STAR | a fashion magazine called PEACH opens, turns its pages and comes to life | 136 BPM speed garage |

    python3 glam/music.py gold work/g_gold.wav
    python3 glam/gold.py work gold.mp4

`cover.py` also needs `PlayBlackIt.ttf` in `work/fonts`: Playfair Display Black Italic (SIL Open Font License, npm `@fontsource/playfair-display`, converted from woff2 with fontTools).

## Six club films (`club/`)

Dark, hard and made for a big screen. Stills and the logo only.

| film | look | music |
|---|---|---|
| `laser.py` LASER | a black room, haze and beams that write the name | 140 BPM peak-time techno |
| `riot.py` RIOT | black, white and one red; a room whose walls are LED screens | 172 BPM drum and bass |
| `prism.py` BLACK PRISM | black glass breaks and closes around her; white light in, colour out | 148 BPM hard trance |
| `stage.py` MAIN STAGE | the floor itself: screens, moving lights, CO2, confetti and a crowd, all drawn in code | 128 BPM main-room house |
| `mirror.py` MIRROR BALL | a turning ball, the name in mirror tiles, spots of light crossing the room | 124 BPM disco house |
| `fire.py` FIRE | a black room, a name that burns, sparks | 132 BPM bass house |

    python3 club/music.py laser work/c_laser.wav
    python3 club/laser.py work laser.mp4
