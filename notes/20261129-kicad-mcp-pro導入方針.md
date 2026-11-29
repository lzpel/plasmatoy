# kicad-mcp-pro 導入方針

2026-11-29 記録。KiCad の設計作業に MCP サーバー [kicad-mcp-pro](https://github.com/oaslananka/kicad-mcp-pro) (4.25.0, AGPL-3.0) を導入する方針にした。

## 方針

- 回路図・基板の編集と ERC/DRC は kicad-mcp-pro 経由で Claude Code から行う
- KiCad と ngspice は `lzpel/home` のランチャー (`bin/kicad`, `bin/ngspice`) で入れたものを使う
- 形状が数式で決まる部分 (コイル、電極など) は MCP ではなくスクリプト (`kipy` / `pcbnew`) で生成する

## 導入方法

1. KiCad 10.0.8 ポータブル版: Git Bash で `kicad` を実行する (`~/bin/out/` に取得・展開される)
2. KiCad の「設定 → プラグイン」で IPC API を有効にし、KiCad を再起動して基板エディタを開く
3. ngspice 46: `~/bin/ngspice` と `~/bin/ngspice.cmd` を置き、一度 `ngspice` を実行して展開する
4. サーバー本体: `uv tool install kicad-mcp-pro`
5. `plasmatoy` で Claude Code に登録する (プロジェクトスコープ。設定はリポジトリ直下の `.mcp.json` に保存される)

```bash
claude mcp add kicad --transport stdio --scope project \
  -e 'KICAD_MCP_PROJECT_DIR=plasma_board/plasma_board' \
  -e 'KICAD_CLI_PATH=${USERPROFILE}\bin\out\kicad-10.0.8-portable\bin\kicad-cli.exe' \
  -e 'KICAD_CONFIG_HOME=${USERPROFILE}\bin\out\kicad-10.0.8-portable\config' \
  -e KICAD_MCP_PROFILE=expert -e KICAD_MCP_OPERATING_MODE=experimental \
  -- kicad-mcp-pro --transport stdio
```

6. Claude Code を再起動する (登録やモードを変えるたびに必要)

設定の要点:

- 既定は読み取り専用 (`default` / `readonly`)。編集には `expert` / `experimental` が要る
- IPC 未接続だと基板の配置・配線ツールは一覧に出てこない
- `KICAD_CONFIG_HOME` を渡さないと、`kicad-cli` がライブラリを見つけられず ERC が警告だらけになる
- ngspice は PATH 上の `ngspice.cmd` が自動で見つかる (拡張子なしのスクリプトは Windows のプロセスから実行できない)

## 有用性 (2026-11-29 に確認した範囲)

USB Type-C で 555 が LED を約 1Hz で点滅させる基板 (`plasma_board/`、部品 11 個、32×20mm) を MCP 経由で作成した。

- できた: 部品検索、回路図生成、基板への取り込み、配置、配線、ビア、ベタ、保存。ERC 違反 0、DRC エラー 0・未配線 0
- 弱い: 回路図の自動レイアウトはラベル接続の羅列になる。自動配置は品質スコアが下がるとして却下され、配置座標と配線経路は Claude がパッド座標から計算して指定した。部品が数十個になると同じやり方は厳しい
- 誤検知: 環境起因の警告でゲートが止まり、`force` での通過が 1 回必要だった
- シミュレーション: KiCad の GUI シミュレータは外部から操作できない。サーバーは ngspice の実行ファイルを起動する方式で、同梱の `ngspice.dll` は使わない

## 未確認

- MCP の `sim_run_transient` そのものの実行 (ngspice 単体では同じ呼び出し方で動作確認済み。`sim/usb_blink.cir`、刻み 0.2ms 以下)
- 自動配線 (Freerouting)、沿面距離チェック
- 実機での動作 (555 は自作の簡易モデルでのシミュレーションのみ)

## 運用上の注意

- `plasma_board/` は git 未追跡。MCP に編集させる前にコミットする
- `make home` は `~/bin/out/` を消すので、KiCad と ngspice の再取得が走り、KiCad の設定 (API 有効化を含む) も消える
- 解析結果は KiCad の画面には出ない。数値は Claude が受け取り、グラフは `ngspice usb_blink_plot.cir` か Claude の作図で見る
