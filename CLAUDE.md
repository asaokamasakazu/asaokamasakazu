# プロフィール README（asaokamasakazu/asaokamasakazu）

GitHub のプロフィールページに出る `README.md` と、そこに載せる画像を置くリポジトリ。

## 構成

| 置き場 | 中身 | 更新のされ方 |
|---|---|---|
| `stats/` | My GitHub Stats のターミナル風カード 4 枚を、1 枚の SVG（`cards.svg`）に描く | Actions（`.github/workflows/stats.yml`）が 1 日 2 回作り直し、bot が commit する |
| `panels/` | About Me・Languages and Tools・My Favorites のドット風ウィンドウ | 手元で `python3 -B panels/generate.py` を流して commit する。CI は作り直さない |
| `icons/` | 見出しの 16×16 のドット絵アイコン | 手で管理する静的ファイル。生成スクリプトは無い |

それぞれの注意点は、ファイルを触ると読み込まれる `.claude/rules/` にある。
- ターミナル風カード: `stats-cards.md`
- ドット風ウィンドウ: `pixel-panels.md`

## README と GitHub の制約（両方に共通）

- **GitHub は README の CSS を消す。** `style` 属性も `<style>` も消え、img に残るのは `width`・`height`・`align`・`alt` くらい。余白や並びは SVG の中で作る。
  - 例: カード 4 枚を別々の img にしたら、間隔が空白文字と `<p>` の余白になって揃わなかった。
- **画像はどれも横幅 970 の SVG にする。** 同じ倍率で縮むので、ウィンドウの端と文字の大きさが揃う。プロフィールページの README の列は 846px。
- **img の `width` と `height` は生成スクリプトが書く**（`size_in_readme`、値は SVG の 2 倍）。手で直さない。
  - 読み込む前に場所を取っておき、下の内容がずれる（CLS）のを防ぐため。GitHub が `max-width:100%; height:auto; max-height:<height>px` を足すので、縦横比で場所が取られる。
  - 2 倍にしているのは、970 より広い列でも横幅いっぱいに広げるため。
  - スクリプトは README に `<img src="<パス>" width=…` がちょうど 1 つあることを前提にしていて、無ければ止まる。新しい画像を足すときは、先に `width="0"`（パネルなら `alt=""` も）を付けた img を README に書いてから流す。
  - `size_in_readme` は `stats/generate.py` と `panels/generate.py` に同じものがある。直すときは両方とも直す。
- **アニメーションは SVG の中の SMIL（`<animate>` など）で作る。** img として表示されるので、JavaScript は動かず、外部のフォントや画像も読めない。
- **alt（読み上げ用の文）**
  - パネルの alt は、`panels/generate.py` が SVG の `aria-label` を写して書く。手で直さない。
  - カードの alt は手で書いた要約で、カードの中身が変わっても書き換わらない。

## 見出しのアイコン（`icons/`）

- 16×16 の黒いタイルの上に、#e6edf3 と #000000 の 2 色で描く。黒いタイルが無いと、ライトモードで白い線が消える。
- タイルの下に透明な 2 行を足して 16×18 にし、README では `align="absmiddle"` で 32×36 にする（末尾の Thanks だけ 24×27）。
  - GitHub の既定の配置だと、アイコンが見出しの文字の中心からずれる。この組み合わせで、Chrome で測ったずれが 0.2px 以下になった。
- 表示の大きさは 16 の倍数にする。ドットの太さを揃えるため。

## 作業の進め方

- **見た目を変えるときは、先にモックを作る。** 作業用の場所で案を複数作り、README と同じ 846px の列と #0d1117 の背景で並べて見せる。どれにするかは自由記述で選んでもらう。
- **案が選ばれただけではリポジトリを触らない。** 「実装して」と言われてから generate.py に入れる。
- **commit と push は指示があるまで行わない。**
- **push の前に `git pull --rebase` する。** master には bot が 1 日 2 回 commit するため。衝突しやすいのは README のカードの高さの行と `stats/cards.svg`。
