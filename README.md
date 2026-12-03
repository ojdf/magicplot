# MagicPlot

An interactive Python and Qt plotting widget for scientific data, built on
[pyqtgraph](https://www.pyqtgraph.org/).

## Features

- Plot 1D data as lines or bars, and 2D images with selectable colour maps.
- Update plots with live data.
- Annotate plots and explore regions of interest.
- Apply transforms and run analysis plugins, including custom Python code.
- Use MagicPlot as a standalone window or embed it in a Qt application.

## Installation

From a checkout, install MagicPlot and its dependencies:

```sh
python -m pip install .
```

## Quick start

```python
import magicplot
import numpy as np

app = magicplot.pyqtgraph.mkQApp()
window = magicplot.MagicPlot()
window.plot(np.arange(600).reshape(20, 30))
window.show()
app.exec_()
```

Run `python demos/live.py` for a live-updating 2D image, or
`python demos/live_1d.py` for a live-updating 1D line plot.

## Documentation

The [documentation source](doc/source/index.rst) covers plotting, analysis,
transforms, shapes and regions of interest. To build the HTML documentation
from the project root:

```sh
python -m pip install -r doc/requirements.txt
python -m sphinx -b html doc/source doc/build/html
```

Open `doc/build/html/index.html` in a browser.

## Durham Adaptive Optics

MagicPlot is used in the
[Durham Adaptive Optics (DAO)](https://github.com/Durham-Adaptive-Optics/)
ecosystem. The [daoShmViewer](https://github.com/Durham-Adaptive-Optics/daoTools/blob/main/gui/daoShmViewer.py)
in daoTools embeds MagicPlot to display shared-memory data.

- [daoBase repository](https://github.com/Durham-Adaptive-Optics/daoBase) |
  [daoBase documentation](https://daobase.readthedocs.io/en/latest/)
- [daoTools repository](https://github.com/Durham-Adaptive-Optics/daoTools) |
  [daoTools documentation](https://daotools.readthedocs.io/en/latest/) |
  [daoShmViewer guide](https://daotools.readthedocs.io/en/latest/gui.html#daoshmviewer)

## Authors and licence

MagicPlot was created by Ollie Farley and is maintained by
[David Barr](https://github.com/davetbarr). See [LICENSE](LICENSE) for the MIT
licence and copyright notices.
