# claude-canvas-explainer

A Claude Code skill that explains a project, a codebase or a system as [Obsidian](https://obsidian.md) canvases, instead of a wall of text. It also checks its own drawings for overlapping boxes and arrows that go nowhere.

## Needs
python3 and Obsidian.

## Install
```sh
git clone https://github.com/SidtehDuck/claude-canvas-explainer.git
cp -r claude-canvas-explainer/skills/* ~/.claude/skills/
```
Then ask Claude to "explain this project as a canvas".

## Credits
The method comes from [visual-explainer](https://github.com/nicobailon/visual-explainer) (MIT), [archify](https://github.com/tt-a1i/archify) (Apache-2.0) and [Understand-Anything](https://github.com/Lum1104/Understand-Anything) (MIT).

MIT licensed.
