<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 機能テンプレート

1つのフォルダごとに機能を分ける。ドキュメントフォルダ内に`features/<slug>/`を配置する。`design.md`が最初であり、多くの場合、機能のすべてを表す。`implementation.md`と`testing.md`はコードが初めて実装された（またはユーザーが要求した）場合に追加される。*斜体*内のテキストはガイドである；コピーしない。適用しないセクションは省く。

- `references/design.md`(#designmd-the-feature-note)
- `references/implementation.md`(#implementationmd-once-code-exists)
- `references/testing.md`(#testingmd-on-ecode-exists)

## design.md: the feature note

***現在**の設計を説明；場所を直接編集し、履歴に過去の内容を残します。この設計が機能の数値を所有し、他のドキュメントはその数値を名前またはテストで参照するだけで、コピーはしません。`**Status:** <status>`はヘッダーに正確にこの形で記述し、チェックがそれを読み取り、GDDのインデックスと比較します。小さな機能のノートは15から30行程度です。*

~~~markdown
# <Feature name>

**Status:** designed · **Updated:** <YYYY-MM-DD> · [GDD](../../GDD.md)

<One paragraph: what the player does and feels, and how it changes play. Name the pillar it serves.>

## Rules
*Numbered, precise, testable: what triggers what, in what order, and what can't happen.*
1. …

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|

## Edge cases
- *(pause, death mid-effect, stacking, max values, quitting mid-feature, input spam)*

## Open questions
- [ASSUMPTION] …

## History
- <YYYY-MM-DD>: designed.
~~~

これらのセクションは、機能が必要な場合にのみ追加します：**相互作用**（他の機能に影響を与えるリスト、リンク付き）、**感覚とUI**（イベントごとのフィードバック、HUD、オンボーディング）、**非目標**（意図的に行わないこと）。`implementation.md`と`testing.md`が存在する場合、`· [Implementation](implementation.md) · [Testing](testing.md)`をヘッダーに追加します。

## implementation.md: once code exists

***コードの現状**の説明：それを読むこと。実際のパス、名前、定数を使用します。共有構造はARCHITECTURE.mdに存在し、そこをリンクするようにし、再記述しないでください。ユーザーがコードの前に計画を望む場合、アプローチを「**計画段階（コードはまだ作成されていません）**」で始めて、コードが完成した後にそれを書き直します。*

~~~markdown
# <Feature name>: implementation

**Updated:** <YYYY-MM-DD> · [Design](design.md) · [Testing](testing.md)

## Approach
<A few sentences: the shape of the solution and why. Name a rejected approach if it was a real option.>

## Code map
| File / module | Role in this feature |
|---|---|
| `src/systems/combo.ts` | meter and multiplier state |

## Data and config
- **Config constants:** *(name → the design.md number it holds, e.g. `COMBO_MAX_MULT` = max multiplier)*
- **Persistence:** *(what is saved and the save version, or "none")*

## Deviations from design
*Where the code differs from design.md and why. Each one either updates design.md (and logs a decision) or is a bug to fix. Empty means the code matches the design.*

## History
- <YYYY-MM-DD>: implemented in <commit>.
~~~

必要がある場合にのみ追加：**フロー**（発行・消費されるイベント、更新順序、状態図）、**パフォーマンス**（フレームごとのコスト、プーリング、アセットサイズ）、**リスクとTODO**。

## testing.md: once code exists

*各基準はdesign.md内のルールまたは数字にマッピングされ、その証明、または証明がない理由（`references/doc-rules.md`内の証明注記）で終了する。チェックされていないものはまだ証明されていないこととなり、これは有用な情報である。*

~~~markdown
# <Feature name>: testing

**Updated:** <YYYY-MM-DD> · [Design](design.md) · [Implementation](implementation.md)

## Acceptance criteria
- [x] <Checkable statement, worded as narrowly as its proof>. *(`tests/<file>.test.ts` › <suite>)*
- [x] <Statement>. *(manual check <date>: <device or browser>, <anything stubbed>)*
- [ ] <The part not proven yet>. *(not proven: <no test / the test checks less / needs a device>)*

Covered in [<other feature>](../<slug>/testing.md): <a rule whose criterion lives there>.

## Playtest checks
1. *(steps a person runs, with the expected result and the device)*

## History
- <YYYY-MM-DD>: criteria written.
~~~

重要である場合にのみ追加：**監視すべきメトリクス**（プレイテストで測定するべき項目、e.g。"800mでの平均倍率、目標×1.5〜2"）および **リグレッションリスク**（この機能が破壊される可能性のあるものと、それらを守るテスト）。
