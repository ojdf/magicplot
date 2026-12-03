# Changelog

## Unreleased

### Added

- Right-click controls for 2D colour maps and for switching the latest 1D trace
  between line and bar plots.
- Explicit `plotMode` selection for ambiguous two-column images.
- A runnable starter example and usage guide for Code analysis.
- Live 1D and 2D examples in `demos/`.
- Regression tests for plotting, transforms, analysis, shapes and ROI handling.

### Changed

- Transform jobs use per-request data and parameter snapshots and route results
  to the originating plot item. Analysis jobs are serialized with the latest
  pending input retained.
- Analysis and transform plugins are imported as modules and must import their
  own dependencies and base classes.
- The first frame of an initially empty 2D image fits the view; later frames
  preserve the user's view.
- ROI plot windows remain open with their last data when their ROI is removed.
- On macOS, plot context menus use the Fusion style for reliable hover handling.
- Refreshed the Sphinx documentation with DAO-inspired styling, usage guides and
  links to DAO and daoShmViewer. Added David Barr as author and maintainer.

### Fixed

- Manually selected histogram levels no longer reset on new image frames.
- Plot data readouts, ROI selection and lifecycle, shape drawing and list-model
  handling, including dialog cancellation and duplicate signal connections.
- Transform parameter widgets, stale transform results and data dimensionality
  handling in bundled transform and analysis plugins.
- Live example shutdown and package discovery when the demos directory exists.
- Package licence file metadata.
