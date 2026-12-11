<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# GDD テンプレート

`GDD.md` ドキュメントフォルダにこの内容をコピーしてください。GDD はゲーム全体についての1ページで、なぜ存在するのか、どのような体験を提供するのか、そしてその機能のマップを示しています。各機能のルールや数値はそれぞれの `design.md` に記載されます。GDD には1行の要約とリンクが含まれます。

ヘッダーの`Feature index`、`Decisions`、`Change log`を原文通りに保持する：ヘッダーのリンクはこれらを指す。ファイルが存在する場合にのみ`· [Architecture](ARCHITECTURE.md)`をヘッダーに追加する。適用していない要約行またはオプションセクションは省く。*斜体*内のテキストはガイドである；コピーしない。

~~~markdown
# <Title> — Game Design Document

**Version:** 0.1 · **Updated:** <YYYY-MM-DD> · [Features](#feature-index) · [Decisions](#decisions) · [Change log](#change-log)

## Summary
<2–4 sentences: who the player is, what they do, what makes it fun, how a run or game ends.>

| | |
|---|---|
| Genre and camera | |
| Audience | <age, skill, casual or core> |
| Platforms and input | |
| Session | <one run or level, total playtime> |
| Engine | <one line; mark [ASSUMPTION] if not chosen> |
| Scope | <jam / prototype / small release, deadline> |
| References | <games this feels like, and what's taken from each> |

## Pillars
*3 to 5. A pillar is a short bold statement plus one sentence on the choices it settles. Pillars end design arguments, so a pillar nobody could disagree with ("fun gameplay") is not one.*
1. **<Pillar>.** <What it makes you choose, and what it rules out.>

## Core loop
```
<action → reward → growth → harder challenge → back>
```
- **Seconds:** *(the moment-to-moment features, linked)*
- **Minutes:** *(recurring events)*
- **Session and between sessions:**

## Feature index
*One row per feature; this table is the map of the game and the checker keeps it in step with features/. A row links its design.md once that exists.*

| Feature | Status | Scope | Summary | Docs |
|---|---|---|---|---|
| Lane movement | implemented | MVP | Swipe between 3 lanes; jump and duck | [design](features/lane-movement/design.md) |
| Combo | designed | MVP | Stunts fill a meter for a ×1–×5 multiplier; a hit resets it | [design](features/combo/design.md) |
| Leaderboard | idea | later | Weekly distance board | — |

## Milestones
*Each ends in something playable. M1 is usually a greybox of the core loop.*
1. **M1, greybox core loop:** <features> · done when: <a checkable statement>

## Decisions
*IDs run in sequence and are never reused; a superseded decision stays, marked "→ superseded by D-n".*

| ID | Date | Decision | Alternatives considered | Why | Affects |
|---|---|---|---|---|---|
| D-001 | <date> | | | | |

## Open questions
- **Assumptions to confirm:** *(every [ASSUMPTION] in the GDD)*
- **Risks:** *(design "is X fun?", tech, scope; each with how you'll find out)*

## Change log
**0.1 (<date>):** first draft.
~~~

## オプションセクション

GDD に、マイルストーンの後に必要になる場合に追加します：

- **スクリーンおよびフロー：** `Boot → Title → Game ⇄ Pause → Results → Title` に、1行1画面をリンクし、その画面が所属する機能を示す。
- **方向：** がすべての機能に共通するルールを1つの短い段落で記述する。決定された内容のみ：トーンと物語、アート（スタイル、パレット、危険と安全の読みやすさ）、音声、ゲームの体験（ヒット、報酬、失敗の感じ方）、アクセシビリティおよびローカライズ。
- **ゲームレベルでの受容：** が機能を越えて共通する基準（「初回プレイヤーがテキストを読まずに60秒以内に1回のランを終える」；「<device> での60fps」）のみを定める。

変更履歴の行は1バージョンごとに1行に抑え、詳細はリンク先の `**0.2 (<date>):** combo designed ([combo](features/combo/design.md)); D-003 logged.` に記載します：
