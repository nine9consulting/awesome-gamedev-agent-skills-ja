<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ブレンドツリー、レイヤーおよびヒューマノイドIK (Unity 6.3 LTS)

`unity-animation`の深さ。Unityのアニメーションセクションおよび`ScriptReference/Animator`と比較確認済み。

## ブレンドツリー

ブレンドツリーは、1つまたは2つの`Float`パラメータを使って複数のクリップをブレンドし、連続した動作（idle → walk → run、または8方向移動）を1つのノードで表現する。

- **1D** — 1つのパラメータ (e.g. `Speed`). クリップを軸に配置（0=idle、2=walk、6=run）；ツリーはパラメータの位置に基づいてクロスフェードする。
- **2D シンプル方向** — 各異なる方向（前、後、横）に切り抜きを行う。
- **2D フリーフォーム方向 / カルテシアン** — 2D領域における任意の切り抜き配置 (`MoveX`, `MoveY`); 自由な直交座標系で方向のないペア（速度 × 回転）を扱う。

スクリプトから浮動小数点数パラメータのように正確に制御する：理想的には減衰を考慮した値を用いる。

```csharp
_anim.SetFloat("Speed", speed, 0.1f, Time.deltaTime);   // dampTime smooths the blend
_anim.SetFloat("MoveX", moveX);
_anim.SetFloat("MoveY", moveY);
```

ヒント：ブレンドしきい値をクリップの実際の根速度に合わせることで、足がスライドしないようにする。

## アニメーションレイヤー + アバターマスク

レイヤーは、基本的な移動レイヤーの上に、上半身の動作（視線調整、投げ）を重ねることを可能にします。

- 各レイヤーには **weight**（0～1）と **ブレンドモード** があり、`Override`（置き換え）または `Additive`（ベースポーズの上に追加）が適用される
- **アバターマスク** は、特定のボーン（e.g：脊柱＋腕）に制限をかけるため、足は歩行を続けながら腕は目標へ向かう

```csharp
int aimLayer = _anim.GetLayerIndex("UpperBody");
_anim.SetLayerWeight(aimLayer, isAiming ? 1f : 0f);   // fade the layer in/out
```

## ヒューマノイドIK (`OnAnimatorIK`)

IKは、アニメーションポーズがサンプルされたとき、手や足、視線をターゲットへ調整する *after* は、ヒューマノイドアバターと **IKパス** がレイヤーに有効になっている必要がある

```csharp
[SerializeField] private Transform lookTarget, rightHandTarget;

// Called by the Animator once per frame, per layer, when IK Pass is on.
private void OnAnimatorIK(int layerIndex)
{
    if (lookTarget)
    {
        _anim.SetLookAtWeight(1f);                 // overall look-at weight
        _anim.SetLookAtPosition(lookTarget.position);
    }
    if (rightHandTarget)
    {
        _anim.SetIKPositionWeight(AvatarIKGoal.RightHand, 1f);   // 0..1 blend toward target
        _anim.SetIKRotationWeight(AvatarIKGoal.RightHand, 1f);
        _anim.SetIKPosition(AvatarIKGoal.RightHand, rightHandTarget.position);
        _anim.SetIKRotation(AvatarIKGoal.RightHand, rightHandTarget.rotation);
    }
}
```

`AvatarIKGoal`の値：`LeftFoot`、`RightFoot`、`LeftHand`、`RightHand`。重みを0に戻すことでIKがスムーズに解放される。

### 斜面地面用の足IK

- 移動状態に **足IK** を有効にする
- 各足からレイキャストを行い、`SetIKPosition`/`SetIKRotation`で表面のポイントと法線を取得し、足が斜面に着地するようにする。

## 注意事項

- `OnAnimatorIK`外部のIK呼び出しは無視される。
- `SetLookAtWeight`には追加のボディ/ヘッド/目/カーブパラメータがある — 1引数のオーバーロードは一般的なケースのショートカット。
- レイヤー重みとIK重みは自動でリセットされません。脱離時やポーズが止まっている場合は、0にlerpして調整してください。
- 加算レイヤーは、各クリップの参照ポーズからの差分を加算する。参照ポーズは、クリップの最初のフレームであるが、**加算参照ポーズ** がインポート設定で有効になっていない場合、そのフレームが中立ポーズでなければ、全体のレイヤーがオフセットされる。中立フレームを選択する
