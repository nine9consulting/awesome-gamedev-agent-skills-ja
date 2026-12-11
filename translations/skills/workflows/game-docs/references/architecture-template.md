<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ARCHITECTURE テンプレート

コードの構造が複数の機能に共通する（セーブフォーマット、イベントバス、シーンフローなど）場合、またはユーザーが要求した場合に、`ARCHITECTURE.md` に GDD の横にコピーします。それまで、エンジンは GDD の要約に1行だけになります。もし GDD が別のファイル名を持っている場合、`[GDD](GDD.md)` のリンクをそれに合わせます。各機能の独自のモジュール、データ、イベントはその `implementation.md` に記述され、共有部分についてはここにリンクされます。

**コードをそのまま説明**：リポジトリを読むこと。実際のパスと名前を使用する。まだ内容がないセクションは省く。*斜体*内のテキストはガイドである；コピーしない。

~~~markdown
# <Title> — Architecture

**Updated:** <YYYY-MM-DD> · [GDD](GDD.md)

## 1. Stack
| | |
|---|---|
| Engine / framework | <name + exact version> |
| Language | |
| Build / bundler | |
| Target runtime | <browsers, devices, OS versions> |
| Key libraries | |
| Hosting / distribution | |

## 2. Structure
*Scenes/states and how control moves between them; the main loop (fixed vs variable step); who owns the game state.*
```
<diagram: e.g. Boot → Title → Play ⇄ Pause → Results, or a module dependency sketch>
```

## 3. Module map
| Module / folder | Responsibility | Used by features |
|---|---|---|
| `src/systems/runSim.ts` | one run as pure logic, no rendering | [combo](features/combo/implementation.md), … |

## 4. Cross-cutting conventions
- **Events / messaging:** *(bus or direct calls; the list of shared event names and payloads; who may emit)*
- **Config and tuning:** *(where tunables live, e.g. one `config.ts`; naming; how design.md numbers map to constants)*
- **Data / content:** *(data file formats, where content tables live)*
- **Persistence:** *(save format, storage, current save version, migration rule)*
- **Randomness:** *(seeded RNG? where seeds come from; determinism requirements)*
- **Rendering / UI layering:** *(canvas vs DOM overlay, scaling, safe areas)*
- **Input:** *(abstraction layer, devices)*
- **Assets:** *(pipeline, naming, budgets)*

## 5. File layout
```
<tree with a short note per folder>
```

## 6. Performance budget
*Target and floor FPS on named devices; draw-call, entity, memory and download-size limits; the "no per-frame allocation" kind of rules.*

## 7. Testing and tooling
*Test runner and how to run it; test folder layout; bots / simulations; debug keys and flags; the manual device check routine. Each feature's testing.md points at specific files.*

## 8. Build and release
*Dev server command and port; build command; versioning; deploy target and steps.*

## 9. Open questions and tech risks
~~~
