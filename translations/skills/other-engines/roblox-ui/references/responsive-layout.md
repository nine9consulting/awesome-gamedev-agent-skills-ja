<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 反応性 Roblox UI

画面サイズに応じてアダプトする必要がある場合や、作者の主なモニタ外にレイアウトの欠陥が現れた場合にこの内容を参照する。

コンテンツ：
- 構造を選び、その次に座標を設定する
- Roblox レイアウトの基本要素（およびflexの配分）
- 安全領域と予約されたコントロール
- 密度と視覚的なリズム
- 必須確認マトリクス
- バンドルされたインスタンスフィクスチャー

## 構造を選び、その次に座標を設定する

1. 持続領域を特定：HUD エッジグループ、ヘッダー、主要コンテンツ、補足詳細、フッター/アクション行、モーダルレイヤー
2. 狭い画面では何が変化するかを決める。二次領域をリフローまたは収縮させる。デスクトップコンポジションを単にスケーリングダウンするだけではいけない。
3. アンカー辺の所有領域をその辺に固定する（`AnchorPoint` が `Position` と一致する必要がある）。レイアウトでは、子要素を直接配置するのではなく、兄弟要素をレイアウトに配置する。
4. 境界付きコンポーネントのサイズと間隔にはオフセットを使用し、比例配置および柔軟な領域サイズにはスケールを使用する。レイアウトのブレークポイントは、デバイス名ではなく `AbsoluteSize` を確認する。スタイルプロジェクトにおいて、`StyleQuery`（`MinSize`/`MaxSize`/`AspectRatioRange` または `PreferredInput`）は、ブレークポイントで `@` セレクタルールを切り替えることができるが、リサイズスクリプトは不要である。

## Roblox レイアウトプリミティブ

| 必要 | プリミティブ | 確認 |
|---|---|---|
| 縦横の流れ | `UIListLayout` | `Padding`、配置、フリックス動作、コンテンツサイズ |
| 行または列の余白を配分する | `UIListLayout` `HorizontalFlex`/`VerticalFlex` | 埋め込み方向を最初に設定する；`UIFlexAlignment` 埋め込み/SpaceBetween/SpaceAround/SpaceEvenly |
| アイテムをそのラインに沿って並べるか、または伸ばす | `UIListLayout` `ItemLineAlignment` | ストレッチはクロス軸を埋める；アイテムの高さ／幅の不均衡を揃える |
| 1つのアイテムが変動空間を吸収するようにする | `UIFlexItem` (`FlexMode`) | フレックスアイテムの子要素；`UIFlexMode` 埋め込み/拡張/収縮/カスタム |
| 一貫性のあるコレクション | `UIGridLayout` | 幅が狭い／広い境界でのセルサイズ；キャンバスのスクロール |
| 真の行と列 | `UITableLayout` | ヘッダーとセルの揃え方；カードコレクションには避ける |
| 内側の間隔 | `UIPadding` | 1つの間隔スケールを使用し、幅計算に含める |
| コンテンツに依存するオブジェクト | `AutomaticSize` | ローカライズ、折り返し、および円形の依存関係 |
| コンテンツ駆動型スクロール | `AutomaticCanvasSize` | スクロール方向と底部への到達可能性 |
| 比例形状/メディア | `UIAspectRatioConstraint` | テキストが多いコンテナに制限をかけない |
| 最小/最大サイズコンポーネント | `UISizeConstraint` | 好ましい幅だけでなく、両方の制限をテストする |
| 範囲制限付きテキストスケーリング | `UITextSizeConstraint` | ローカライズやテレビ距離についてもテストする |
| 意図的なサブツリーのズーム | `UIScale` | 1つのスケールを全体のレスポンシブシステムとして使うのを避ける |

### フレックス配分

Flex は、  `UIListLayout`手作業なしで列や列の空きスペースを共有  `AbsoluteSize`数学。 充填方向を設定し、次に設定する  `HorizontalFlex`(または `VerticalFlex`) へ  `UIFlexAlignment`その軸に沿って空間を分散させる価値。  `ItemLineAlignment`ラインを横に並べたり伸ばしたりする。 ある特定の項目が可変空間(両端に固定ラベル、その間に柔軟なバー)を吸収させるには、親となる  `UIFlexItem`その項目に合わせて設定する `FlexMode`.

```lua
-- Tab bar whose tabs share the width equally, whatever the count:
tabBar.UIListLayout.FillDirection = Enum.FillDirection.Horizontal
tabBar.UIListLayout.HorizontalFlex = Enum.UIFlexAlignment.Fill

-- Slider row: the labels keep their size, the track fills the gap between them.
local grow = Instance.new("UIFlexItem")
grow.FlexMode = Enum.UIFlexMode.Fill
grow.Parent = sliderTrack -- a sibling under the row's UIListLayout
```

セルが両軸で厳密に並ぶ必要がある場合は、`UIGridLayout` を優先する；行または列が実際に変動分配を必要とする場合にのみ、フレックスを使用する。これは、サイズ変更やアイテムの追加・削除時に小さなレイアウトコストを追加するためである。

## 安全領域と予約されたコントロール

インタラクティブな `ScreenGui` コンテンツについては、`ScreenInsets = CoreUISafeInsets` を維持するようにする（デザインに測定された理由がない限り）。装飾的な背景は `None` に意図的に拡張することができるが、インタラクティブな子要素は別々のインセット対応 `ScreenGui` または安全なルートに配置する。`GuiService:GetInsetArea(Enum.ScreenInsets.CoreUISafeInsets)` はカスタム配置が必要な場合に実際のインセット矩形を返す — `ScreenInsets` 引数は必須であり、どのインセットセットを尋ねているかが呼び出しのポイントである。`GuiService.TopbarInset` はトップバーの矩形を独自に返す。

モバイルテストでは、左下の移動制御領域および右下のジャンプ／アクション領域を含める必要があります。コンソールテストでは、デスクトップウィンドウをテレビ解像度に拡大しただけではなく、視認距離およびオーバースキャンを考慮する必要があります。

デバイスラベルからブレークポイントを選ばないでください。構成が使える幅を失う場所を選んでください。たとえば、サイドバー＋グリッド＋詳細ビューは、横方向のカテゴリバー、フル幅グリッド、および別途の詳細状態に切り替わるまで、どの領域もトークン幅になることはありません。タッチ操作では、下部の操作を既存の制御領域から離し、関連ないコントロールヒント行を削除してください。

## 密度と視覚的なリズム

既存のゲームから小さな間隔スケールを導出してください（たとえば 4/8/12/16/24、普遍的なスケールではなく）。このスケールをパディング、ギャップ、アイコンとラベルの間、セクションの分離に再利用してください。大きなギャップは、より強いグループ境界を示します。テキストの役割（タイトル、セクション、本文、メタデータ）を決定し、そのサイズや重量を安定させます。元のアートが異なる範囲をもつ場合でも、一貫したアイコンボックスを使用してください。

## 必須確認マトリクス

| 設定 | 確認 |
|---|---|
| デスクトップ、マウス＋キーボード | ホバー／押下、サイズ変更、極端なウルトラワイドまたは高さ |
| ナーワーなモバイルポートレート | リフロー、タッチの到達範囲、ラッピング、スクロール、安全領域のカットアウト |
| モバイル横向 | 制御の予約、縦方向のスペースが小さい、モーダルの高さ |
| タブレットのような | 密度の問題および余白の過剰 |
| コンソール/ゲームパッド | 初期フォーカス、各方向の端、バックアクション、テレビでの読みやすさ |

すべての設定に対して、開閉、コンテンツが空/満たされた状態、長さの局地的なテキスト、無効およびエラー状態、スクロールの両端、およびキャラクターの再生成を実行してください。観察された欠陥と、それらを修正した正確な変更を記録してください。

## バンドルされたインスタンスフィクスチャー

`../assets/inventory-quality-test.project.json` は隣接する Rojo JSON モデルを `StarterGui` にマッピングする。`rojo build assets/inventory-quality-test.project.json -o inventory-test.rbxlx` をスキルディレクトリから構築する。結果は実際の `ScreenGui` ヒエラルキーを含む — プロシージャル UI スクリプトではない。エクスプローラで確認し、それを使って上記のマトリクスをテストするだけとする。これは意図的に制限された幾何学と明確なカテゴリ/グリッド/詳細階層を使用しており、適応論理、インタラクション行動、データの埋め込み、プロジェクトスタイルはテストシナリオに任せる。変更しないで配布しない。

## 主要参照

- `https://create.roblox.com/docs/ui/on-screen-containers`
- `https://create.roblox.com/docs/ui/position-and-size`
- `https://create.roblox.com/docs/ui/size-modifiers`
- `https://create.roblox.com/docs/ui/list-flex-layouts`
- `https://create.roblox.com/docs/ui/styling`
- `https://create.roblox.com/docs/production/publishing/adaptive-design`
