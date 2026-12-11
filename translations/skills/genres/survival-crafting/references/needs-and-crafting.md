<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 生存性の要件、アイテムの制作ツリー、および構築（深さ）

`SKILL.md`に関する詳細。エンジンに依存しない擬似コード。数字は調整のための出発点です。

コンテンツ：
1. モデルが必要
2. 工作技術ツリー
3. レシピデータと複数ステップチェーン
4. 収集と再生成
5. ベースビルディング
6. 脅威の進行
7. 大きな世界の保存

## 1. モデルが必要

各ニーズは`[0, max]`内の値であり、時間とともに減少し、閾値で結果を引き起こす。結果**段階別**（警告→減衰）を保持することで、プレイヤーが反応できる時間を確保する。

| 必要 | 衰えから | 失敗の結果 | 復元される |
|------|-------------|---------------------|-------------|
| 飢え | 時間、活動 | HPの減少（0） | 食べ物を摂取 |
| 渇き | 時間（飢えより速い） | HPの減少（0） | 飲む |
| 温度 | 周囲の雰囲気、湿度、時間帯 | 極端に寒い/熱いときのHP減少 | 火、避難所、衣類 |
| スタミナ | 走る/作業 | HPが0のときには走れない/攻撃できない | 休息 |
| 健康状態 | 失敗、ダメージの必要条件 | HPが0のときの死亡 | 安全で満腹な再生、回復アイテム |

```python
# Rates as fraction of max per real second (tune so a day cycle has meaningful pressure).
HUNGER_RATE = 0.6 / 60     # ~empty in ~100 s of neglect at this scale (illustrative)
THIRST_RATE = 1.0 / 60     # thirst should bite before hunger
```

設計ノート：
- 喉の渇きは通常、食欲よりも早く減少するため、通常プレイ中に管理でき、無視された場合にのみ危険になるようにすべきである。
- 活動（スプリントや寒さ）に分解を結びつけることで、緊急のプレスを生み出す。
- HUDにゼロになる前に警告状態で必要量を常に表示してください。

## 2. 製造技術ツリー

進化を、**技術ノード** を持つ有向無サイクルグラフとしてモデル化する；レシピは、その前提技術が研究または構築されたときに開放される。これにより、製造は短期的なリストではなく、長期的な目標になる。

```python
tech = {
    "basic_tools":   {"requires": [],               "unlocks": ["stone_axe", "stone_pick"]},
    "workbench":     {"requires": ["basic_tools"],  "unlocks": ["workbench_recipes"]},
    "metalworking":  {"requires": ["workbench"],     "unlocks": ["furnace", "iron_tools"]},
}
def can_unlock(node, owned): return all(r in owned for r in tech[node]["requires"])
```

技術のゲートステーションを設け、ワークベンチ → フュージョン → フォージの順に進むようにし、各ステーションの後ろにレシピを配置することで、プレイヤーが物理的に技術ツリーを構築するようにする。各段階は新しい資源段階（石 → 鉄 → 高級）にアクセスを提供し、収集→製造→到達のループを閉じる。

## 3. レシピデータと複数ステップチェーン

```python
# Intermediate products make crafting feel like progression, not a vending machine.
recipes = {
    "plank":     {"inputs": {"log": 1},                 "output": ("plank", 2), "station": None},
    "nails":     {"inputs": {"iron_ingot": 1},          "output": ("nails", 4), "station": "forge"},
    "wall":      {"inputs": {"plank": 4, "nails": 2},   "output": ("wall", 1),  "station": "workbench"},
}
# Refining (log -> plank, ore -> ingot) before assembly (plank+nails -> wall) adds depth
# without more raw resource types.
```

## 4. 収集と再出現

- ノードはHPやツールのレベル要件を持ち、**ドロップテーブル**（重み付き；`procedural-gen`におけるテーブルメカニクス）を備えている。不適切または弱いツールを使用すると、収穫が得られず、または遅延する。
- リスポーンを実現し、世界が永久に削られることを防ぐ：タイマーによる再生、またはプレイヤーが離れた際にゾーンベースで再出現。基地周辺での資源の不足が探索を促進する。
- ツールのランクがノードタイプを制御する（拳 → 木；石のピック → 石／鉱石；金属のピック → 硬い鉱石）ことで、「遠くへ探索する」ことが「より良い収集を解錠する」ことへと変化する。

## 5. 基地建設

- **グリッド／スナップ配置：**はグリッドに、あるいは既存のパーツのソケットにスナップし、配置前に重なりがないこと、適切な地面にあり、到達可能であることの検証を行う。
- **構造的整合性（オプション）：**による支持・安定性ルールは深みをもたらすが、複雑性を増すため、ファンタジーの必要に応じてのみ追加すべきである。
- **機能：**ベースは貯蔵（追加インベントリ）、製造ステーション（テックゲート）、および脅威サイクルへの防衛（壁・トラップ）を提供する。貯蔵機能によりインベントリの上限が緩和され、プレイヤーは大量に収集し、その後戻ってくるという意図的な物流ループが実現される。

```python
def place(structure, pos, world, inv):
    if not world.is_valid_placement(structure, pos): return notify("Can't build here")
    if not inv.has(structure.cost): return notify("Missing materials")
    inv.consume(structure.cost)
    world.add_structure(structure, pos)     # now functions as storage/station/defense
```

## 6. 威脅の進行

- **日付／夜間：**は収集が昼間、防衛が夜間という自然なリズムを持つ。脅威は夜間に発生または強化される。
- **段階的な進行：**は経過日数、技術レベルの達成、または発生地点からの距離に基づいて脅威を上昇させるため、世界がプレイヤーの力に合わせて進化する。大きな出来事（「血月」のような襲撃）を事前に伝えることで、プレイヤーが基地を準備できるようにする。
- 進行度とバランスの進行に対応する：新たな脅威は、プレイヤーがその脅威に対応するためのツール／防衛を解錠するにつれて、ほぼ同程度に登場すべきである。

## 7. 大規模な世界の保存

生存系の保存は大きく頻繁です。段階的に保存（変更されたチャンクや構造）を行い、`version`を移行用に保持し、安全なイベント（睡眠、日付の切り替え）時に自動保存を行うこと。戦闘中ではなく、中間のイベントで保存するようにし、スロット／バージョン管理のメカニズムは`save-systems`に遅延処理します。
