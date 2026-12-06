# 絵コンテ工房（スマホ用アプリ）

指示を書く／話す → Claudeが絵コンテ（1コマ1行）を作る → コマごとに1枚絵で確認・直す → 確認用の動画を保存 → 「本番を頼む」でClaudeが高画質で書き出す。

- 開く場所：https://claude.ai/artifact/1jE4fds3xsTC7ehmeurGLg（slug 05e549f0-acf2-4556-947e-e12936940699）
- 中身：`index.html`（画面）＋ `engine.js`（tools/studio/index.html の描画部分をそのまま切り出したもの。A="assets/"）＋ assets（キャラ部品・部屋・小物・記号・挿絵・効果音）
- 保存した絵コンテ：アプリのデータ（collection "storyboards"、status「本番待ち」）。Claude は db_list で読んで `renderer/assemble.py` で書き出す
- スタジオ（tools/studio/）や素材を直したら、engine.js と assets を作り直して公開し直す（作り方は会話ログ 2026-12-06 を参照：sed -n でエンジン部分を切り出し、A と window.ST と STUDIO_STYLE を置換）
