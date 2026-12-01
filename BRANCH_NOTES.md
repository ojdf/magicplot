# Feature branch notes

## Context and scope

This branch brings together the MagicPlot review and follow-up work for
interactive plotting, plugin reliability, live updates, packaging and
documentation. It builds on `master` at `2120573`.

## User-facing changes

- The 2D plot context menu offers built-in colour maps. The 1D style menu
  switches the most recently plotted trace between lines and bars; bar widths
  are inferred from x spacing.
- `plot(image, plotMode=2)` explicitly selects a 2D image when an array has
  two columns, which is otherwise detected as 1D x/y data.
- An initially empty image item automatically fits its first frame. Subsequent
  frames leave the zoom and pan in place.
- The Code analysis tab starts with an example that calculates the mean of
  1D y values or 2D pixels. Code runs on a data update when analysis is active,
  must assign `output`, and has full application permissions.
- Removing an ROI freezes its existing plot windows rather than closing them or
  trying to update them from a detached ROI.
- The macOS plot context menus use the Fusion style. A standalone Qt comparison
  identified the native menu style as the source of the reported hover issue;
  the user confirmed the menu-only workaround fixed the MagicPlot demo.
- Live examples are in `demos/live.py` and `demos/live_1d.py`, with stoppable
  update threads.

## Implementation and compatibility

- Transform workers use copied data and parameter snapshots. Results are
  associated with the requesting item and request ID so stale or removed-item
  results are not applied.
- Analysis uses serialized worker jobs and a latest-pending snapshot. Analysis
  plugin `run()` methods execute off the GUI thread and must not access Qt
  widgets.
- Plugin discovery imports each plugin as a module rather than injecting
  globals via `exec`. Custom plugins must explicitly import their base class
  and any dependencies. See the analysis and transform documentation.
- Plot readouts, shape drawing, ROI connections, shape model updates and bundled
  plugins have targeted fixes. Package discovery excludes `demos` while keeping
  MagicPlot's plugin packages.
- The Code analysis plugin executes arbitrary Python; only trusted code should
  be entered.
- The documentation uses the Read the Docs theme with Durham-inspired styling
  and links to daoBase, daoTools and daoShmViewer. Existing Ollie Farley
  attribution is retained alongside David Barr's author, maintainer and
  copyright attribution.

## Verification

From the project root:

```sh
QT_QPA_PLATFORM=offscreen pytest -q
python -m sphinx -E -b html doc/source /tmp/magicplot-docs
python -m pip wheel . --no-deps --wheel-dir /tmp/magicplot-wheel
git diff --check
```

The latest full test run passed **31 tests**. The Sphinx HTML build succeeded
with six existing autodoc warnings. A wheel build and an isolated installation
were checked, including the bundled UI resources and plugins. The documented
quick-start example was exercised offscreen.

## Follow-up considerations

- The Sphinx build still emits existing autodoc warnings.
- The current `project.license` table builds successfully but newer setuptools
  warns that this format is deprecated. Changing it to SPDX metadata requires
  considering the project's declared Python 3.7 support and build-tool floor.
- Headless tests do not replace interactive testing on every supported desktop
  platform. The macOS context-menu workaround was additionally confirmed by
  the user.
