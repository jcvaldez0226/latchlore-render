# latchlore-render

Render pipeline for LatchLore shorts: Blender (Cycles) scenes rendered on a free Kaggle GPU through GitHub Actions.

- `blender/ll.py`: scene library (materials, props, sets, the host robot).
- `render-jobs/kaggle-*.json` + `render-jobs/scenes/*.py`: one render job each. Pushing a job file starts a render.
- `render-results/`: logs and result summaries. Rendered frames and videos are published to the `renders` branch.

No credentials live in this repository. The Kaggle token is an Actions secret.
