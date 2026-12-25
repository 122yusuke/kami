# PEACH — OPEN YOUR EYES（クラブ用オープニングムービー）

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
