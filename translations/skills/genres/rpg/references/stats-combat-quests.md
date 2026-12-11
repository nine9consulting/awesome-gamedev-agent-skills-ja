<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# RPG ステータス、戦闘、およびクエスト（深さ）

`SKILL.md` の背後にあるフォーマルとデータ形状。エンジンに依存しない擬似コード。すべての数値はプレイテストに合わせてチューニングするための出発点とみなす。

コンテンツ：
1. ステータスブロック：ベース、導出値および修正値
2. ダメージフォーマルズ
3. レベルアップ曲線
4. ターンベース対アクション戦闘のタイムライン
5. インベントリおよび装備データ
6. クエスト状態モデル

## 1. ステータスブロック：ベース、導出値および修正値

**ベース**属性と**派生**戦闘ステータスを分離し、1つの属性変更が予測可能に波及し、**修飾子**を別層に保つことで、バフや装備の変更がベース値を腐食しないようにする。

```python
# Base attributes (what leveling/allocation changes)
base = { "STR": 10, "AGI": 10, "INT": 10, "VIT": 10 }

# Derived stats are pure functions of base (+ modifiers). Recompute; never store as truth.
def derive(base, mods):
    s = sum_layers(base, mods)                  # base + flat + percent modifiers
    return {
        "max_hp":  20 + s["VIT"] * 8,
        "attack":  s["STR"] * 2,
        "defense": s["VIT"] * 1 + s["AGI"] * 0.5,
        "crit":    min(0.05 + s["AGI"] * 0.005, 0.50),   # cap it
        "speed":   s["AGI"],
    }
```

モディファイア層（適用順序）：**ベース → フラット追加 → 百分比乗算 → クラム**。アイテムを装備するとモディファイアが追加され、装備解除時に同じモディファイアが削除される。これにより、典型的な「バフが効果を失い、HPが不適切な値になった」というバグを回避できる。パーセンテージの積み重ね方法を決定し、記録する：それぞれの層内で合計（`+20%`と`+30%` → `×1.5`）は線形成長を維持し、乗算（`×1.2 × 1.3` → `×1.56`）は複数のバフが重なると急激に増加する。層内では合計をデフォルトで使用し、少数の特別な効果にのみ乗算を適用する。モディファイアの元のソース（アイテムまたは効果ID）を保存し、その効果を削除することで、正確にその1つを削除できる。

## 2. ダメージフォーマル

2つの一般的なパターン — 1つを選んで一貫性を保つ：

```python
# (a) Subtractive: defense flatly reduces damage. Simple; high defense can trivialize hits.
dmg = max(1, attacker.attack - defender.defense)        # floor at 1 so nothing is immune

# (b) Ratio/mitigation: defense gives diminishing % reduction. Scales smoothly to high numbers.
mitigation = defender.defense / (defender.defense + K)  # K ~ 100: defense == K halves damage
dmg = attacker.attack * (1 - mitigation)                # same as attack * K / (defense + K)

# Layer on: random variance (±10%), crit multiplier, and type effectiveness.
dmg *= rng.range(0.9, 1.1)
if is_crit: dmg *= 1.5
dmg *= type_multiplier(attacker.element, defender.element)   # 0.5 / 1.0 / 2.0
dmg = max(1, round(dmg))                                # round once, at the very end
```

減算は低値では「戦略的」に感じられるが、大きな後半の値では比率のスケーリングが優れている。最終値のみを四捨五入する：各ステップで四捨五入を行うと、各ステップで誤差が発生し、乗算の順序によって結果が変わる。

## 3. レベルアップ曲線

XPと次のレベルの関係が全体の進行を決定する。3つの一般的な曲線：

```python
# Linear-ish (gentle):     next = base * level
# Quadratic (classic JRPG):next = base * level^2
# Exponential (steep):     next = base * growth^level     # growth ~1.2–1.5

def xp_to_next(level, base=100, kind="quadratic", growth=1.3):
    if kind == "linear":      return base * level
    if kind == "quadratic":   return base * level * level
    if kind == "exponential": return int(base * (growth ** level))
```

ガイドライン：初期レベルは速く進む（分単位での報酬）し、後半のレベルは広げて進める。レベルアップ時にステータスの増加やスキルポイントを付与し、次のアンロックを予告してプレイヤーを前進させる。

## 4. ターンベース対アクション戦闘のタイムライン

| | ターンベース | アクション |
|---|---|---|
| 時間 | 節制。選択するには一時停止してください | リアルタイム;反射は重要 |
| イニシアティブ | スピードステータス / ATB ガウジのターン順 | クールダウン/攻撃のタイミング |
| 強み | 深遠な戦術、利用可能 | visceralで、スキル表現に富んだ |
| 構築する際の | ターンスケジューラ（`roguelike`のエネルギースケジューラ） | エンジンの移動/物理スキル |

ATB（「アクティブタイムバトル」）はハイブリッド構造：`speed`によってゲージが満たされ、満たされるとアクターが行動できる

## 5. インベントリおよび装備データ

```python
# Items are data, not code. Define them as resources/assets (see godot-resources /
# unity-scriptableobjects) and reference by id.
item = {
    "id": "iron_sword", "name": "Iron Sword", "slot": "weapon",
    "stackable": False, "max_stack": 1,
    "modifiers": [ {"stat": "STR", "kind": "flat", "value": 3} ],
    "value": 50,
}
# Inventory = list of (item_id, count). Equipment = slot -> item_id.
# Equipping applies the item's modifiers (push); unequipping removes them (pop).
```

## 6. キャスト状態モデル

```python
# A quest is a small state machine with objectives. Persist its state in the save.
quest = {
    "id": "missing_cat", "state": "available",   # available -> active -> complete -> turned_in
    "objectives": [ {"id": "find_cat", "done": False, "count": 0, "needed": 1} ],
    "rewards": { "xp": 150, "gold": 30, "items": ["iron_sword"] },
}
# Game events (kill, pickup, talk) update matching objectives; when all done, state=complete.
# Dialogue conditions read quest state; turning in grants rewards and advances dependent quests.
```

クエスト*定義*とクエスト*進行状況*のデータをセーブに保持し、ゲートの会話文とNPCの行動をクエスト状態によって`dialogue-systems`条件／変数で制御する。
