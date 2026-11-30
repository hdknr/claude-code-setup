# ガイドのリポジトリ

組織のシステム構築ガイドの文書と、その構成要素のデザインシステムを置くリポジトリ（デザインシステムの雛形から作った）。

正本のディレクトリ: design-system

- デザインシステムの正本は `design-system/v<n>/`（spec-loop の版のディレクトリ）。表は `requirements/design/data/`、Q&A 表は `shared/qa.csv`。
- 生成物（`spec-profile/<名前>/`・`tokens/`・`kit/`）は design-system の生成器で作る。手で直さない。
- ガイドの文書は `docs/`（MkDocs）。サイトはどこにもデプロイしない（公開するかは利用者が選ぶ）。
