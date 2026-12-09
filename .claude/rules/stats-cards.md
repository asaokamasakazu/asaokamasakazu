---
paths: stats/**, .github/workflows/stats.yml
---

# ターミナル風カード（stats/）

My GitHub Stats のカード 4 枚（profile・milestones・monthly・visibility）は、`stats/generate.py` が 1 枚の SVG（`stats/cards.svg`）に描く。README と GitHub の制約は CLAUDE.md を参照。

## 作り直しと commit

- **`stats/cards.svg` は Actions が作り直す。** 1 日 2 回（UTC 3:17 と 15:17）作り直し、bot が README と一緒に commit する。手元で作ったものを commit しても、次の実行で上書きされる。
- **カードを変えたいときは、スクリプトだけ commit して push する。** `stats/generate.py` か workflow を変えて master に push すると、その push でも workflow が走ってカードが作り直される。
- **自分のトークンで `stats/` に書き出さない。**
  - Actions のトークンはプライベートリポジトリを見られないので、プライベートの contribution はすべて restricted として返る。visibility カードは、この restricted を private として描いている。
  - 自分のトークンではプライベートも見えてしまい、public と private の割合が変わる。
- **手元で確かめるときは、別のフォルダに書き出す**（例: `python3 stats/generate.py <login> /tmp/out`）。
  - 別のフォルダなら README は書き換わらない。
  - 保存しておいた API の応答から描くこともできる（`--calendar` と `--joined`）。
- **cron を UTC 0 時台に戻さない。** その時間帯は混むため、GitHub の実行が 10 時間以上遅れたことがある。
- **workflow を手で実行（workflow_dispatch）する前に、確認を取る。**
- スケジュールの workflow は、60 日 commit が無いと GitHub に止められる。このカードは毎日日付の行が変わって bot が commit するので、止まらない。

## 見た目の決まり

- **配置**: 2×2 で、カードは幅 480、間隔は 10。
  - 1 枚の SVG にまとめているのは、GitHub が CSS を消すため（CLAUDE.md を参照）。
- **高さ**: カードは行が増えると縦に伸びる。古い行を畳んだり詰めたりしない。
  - 高さは最低 300 で、同じ段の 2 枚は高さを揃える。
  - 伸びると README の img の高さも変わる。スクリプトが書き換え、bot が README も一緒に commit する。
- **フォント**: 閲覧者の環境の等幅フォント（SF Mono・Menlo・Consolas など）を使う。
  - 打ち込むアニメーションの表示幅と、氷山の位置は、1 文字の幅を 13px × 0.6017 として計算している。幅が大きく違うフォントだとずれる。
- **色**
  - 背景は #0d1117 で、値は白（#e6edf3）。
  - キーとタグは青（#58a6ff）、日付・年・月は紫（#bc8cff）。
  - 棒は暗い紫で、強調する棒だけ明るい紫にする。
  - 黄色と水色は使わない。
- **載せないもの**: streak（連続日数）と best day は載せない。
