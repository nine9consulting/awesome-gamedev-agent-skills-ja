"""Extra reference, engine and CampanellaHuB pages for the Japanese edition."""
from pathlib import PurePosixPath

ENGINE_INTRO = {
    "Godot": "シーンとノードを組み合わせて2D・3Dゲームを開発します。GDScript と C# のほか、移動・物理・UI・エクスポートのガイドがあります。",
    "Unity": "C# を使ったゲーム開発の資料です。Input System、物理、アニメーション、NavMesh、ビルドを扱います。",
    "Unreal Engine": "Blueprints と C++ を使ったゲーム開発の資料です。NPC の AI、Enhanced Input、Niagara、ビルド工程を扱います。",
    "Ebitengine": "Go で2Dゲームを開発するエンジンです。描画、操作、音声、テスト、プラットフォーム別ビルドを扱います。",
    "Phaser": "ブラウザー向け2Dゲームの Scene、アセットの読み込み、入力や Arcade Physics を扱います。",
    "PixiJS": "ブラウザーで2Dゲームを描画します。表示ツリー、アセット、ポインター操作、バージョン移行を扱います。",
    "three.js": "ブラウザー上で3Dシーンを構築します。カメラとレンダラー、マテリアル、照明、glTF モデルを扱います。",
    "Bevy": "Rust の ECS を使ってゲームを構築します。コンポーネント、クエリ、スケジュール、状態遷移を扱います。",
    "pygame-ce": "Python で2Dゲームを開発します。イベント・更新・描画のループとヘッドレステストを扱います。",
    "LÖVE": "Lua で2Dゲームを開発します。コールバック、固定更新、ドット絵の描画、セーブを扱います。",
    "Defold": "Lua を使ったゲーム開発の資料です。コレクション、ゲームオブジェクト、メッセージ、Bob CLI を扱います。",
    "Roblox": "Roblox Studio と Luau を使った開発の資料です。キャラクター、永続化、通信、物理、UI を扱います。",
}

SUPPORT = {
    "docs/INSTALLATION.md": ("追加と設定の詳細", "インストーラーとエージェントごとの手動配置、インストールの確認方法。"),
    "docs/COMPATIBILITY.md": ("エージェントとの互換性", "各エージェントの Skills 対応と読み込み場所の一覧。"),
    "docs/SKILL-FORMAT.md": ("Skill のファイル形式", "SKILL.md、メタデータ、付属ファイルの構成と書式。"),
    "docs/VERSION-SUPPORT.md": ("対応バージョン", "ゲームエンジンごとの上流の動作確認対象と検証情報。"),
}

GENRES = {
    "platformer": "プラットフォーマー",
    "roguelike": "ローグライク",
    "rpg": "RPG",
    "card-game": "カードゲーム・TCG",
    "tower-defense": "タワーディフェンス",
    "puzzle": "パズル",
    "visual-novel": "ビジュアルノベル",
    "fps-shooter": "FPS",
    "survival-crafting": "サバイバルクラフト",
    "golf": "ゴルフゲーム",
    "monster-chronicle": "Monster Chronicle",
    "mahjong": "麻雀",
    "fishing": "釣りゲーム",
}
# Editorial associations used for discovery, not upstream routing rules.
ASSOCIATIONS = {
    "platformer": "platformer godot-2d-movement godot-tilemap unity-tilemap-2d unity-input-system phaser-arcade-physics camera-systems input-systems level-design game-feel",
    "roguelike": "roguelike procedural-gen save-systems game-ai godot-tilemap godot-gdscript-headless-testing unity-tilemap-2d ebitengine-game bevy-ecs pygame-core",
    "rpg": "rpg dialogue-systems save-systems game-ai level-design godot-resources godot-ui-control unity-scriptableobjects unity-navmesh unreal-behavior-trees",
    "card-game": "card-game game-ui-ux save-systems godot-resources godot-ui-control unity-scriptableobjects roblox-networking phaser-core pixijs-rendering",
    "tower-defense": "tower-defense game-ai level-design performance-optimization godot-tilemap unity-navmesh unity-scriptableobjects unreal-behavior-trees ebitengine-game phaser-arcade-physics",
    "puzzle": "puzzle level-design input-systems game-ui-ux godot-tilemap unity-tilemap-2d ebitengine-game pygame-core phaser-core love2d-core defold-core",
    "visual-novel": "visual-novel dialogue-systems save-systems game-ui-ux audio-design godot-ui-control unity-scriptableobjects pixijs-rendering",
    "fps-shooter": "fps-shooter camera-systems physics-tuning game-feel input-systems godot-physics godot-multiplayer unity-physics unreal-enhanced-input unreal-cpp-gameplay roblox-networking",
    "survival-crafting": "survival-crafting procedural-gen save-systems game-ui-ux godot-resources unity-scriptableobjects unreal-cpp-gameplay roblox-datastores",
    "golf": "physics-tuning camera-systems game-feel prototype-fast godot-physics godot-3d-essentials unity-physics unreal-blueprints threejs-scene-setup",
    "monster-chronicle": "rpg game-ai save-systems game-ui-ux godot-resources unity-scriptableobjects",
    "mahjong": "card-game game-ui-ux save-systems game-docs godot-ui-control unity-scriptableobjects roblox-networking phaser-core",
    "fishing": "game-feel input-systems audio-design save-systems physics-tuning godot-audio unity-input-system love2d-core",
}
GUIDES = {
    "golf": ("ゴルフゲーム", "ショットの感触、打球の軌道、着地後の転がりを1ホールで検証する。", "disciplines/physics-tuning/"),
    "roguelike": ("ローグライク", "シードで再現できるダンジョン、手番、ラン単位の保存を組み立てる。", "genres/roguelike/"),
    "monster-chronicle": ("Monster Chronicle", "収集・育成型RPGを想定し、モンスターの定義、個体データ、進行を分ける。", "genres/rpg/"),
    "tcg": ("TCG", "カードの定義と効果処理、対戦ルールを表示層から独立させる。", "genres/card-game/"),
    "tower-defense": ("タワーディフェンス", "経路、ウェーブ、標的選択、資金の伸びを小さなマップで検証する。", "genres/tower-defense/"),
    "mahjong": ("麻雀", "リーチ麻雀を題材に、牌の状態、手番、鳴きの裁定、得点を分離する。", "genres/card-game/"),
    "fishing": ("釣りゲーム", "投げる、待つ、合わせる、取り込むまでの手応えを作る。", "disciplines/game-feel/"),
}


def reference_routes(documents, supplementary):
    routes = dict(supplementary)
    for path in documents:
        base, kind, ref = split_resource(path)
        if not kind:
            continue
        base = base.removeprefix("skills/")
        routes[path] = f"{base}/{kind}/{PurePosixPath(ref).with_suffix('').as_posix()}/"
    return routes


def split_resource(path):
    for kind in ("references", "assets"):
        base, sep, item = path.partition(f"/{kind}/")
        if sep:
            return base, kind, item
    return path, "", ""
