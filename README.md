# Picture Dictionary(絵じてん)

小学校英語の絵カードアプリ。`index.html` 1枚と `images/` の絵カードだけで動きます(依存ゼロ・ビルド不要)。
学習の記録(単語バンク・My Speech・録音など)は端末のブラウザ内にだけ保存し、外部へは送りません。

- 公開: GitHub Pages / Vercel(`index.html` をそのまま配信)
- `gas/` … Google Apps Script で配信するときの入れもの
- `promo/` … 紹介動画などの素材(アプリ本体とは無関係)

## テスト(Playwright の操作テスト)

`tests/` に、実際のブラウザで画面を操作するテストがあります。サーバはテストが自分で立てます。

```sh
pip install pytest playwright
python3 -m playwright install chromium   # ブラウザが手元に無いときだけ
python3 -m pytest tests/ -q
```

- 使う Chromium は `PD_CHROME=/path/to/chrome` で指定できます(未指定なら `/opt/pw-browsers/` → playwright 同梱の順にさがします)。
- 読み上げ(`speechSynthesis.speak`)は記録用に差しかえてあり、音は出ません。マイクは Chromium のにせデバイスを使います。
- 外部への通信(Google Fonts など)はテスト中は止めています。

| ファイル | 中身 |
| --- | --- |
| `tests/test_regression.py` | 今ある主要機能(学ぶ・単語バンク・フラッシュカード・練習・スペリング・ビンゴ・かるた・神経衰弱・My Speech)の回帰テスト |
