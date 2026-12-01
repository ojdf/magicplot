MagicPlot
=========

.. container:: mp-hero

   Interactive plotting for scientific data

   MagicPlot is a Python and Qt plotting widget for displaying and exploring
   one-dimensional traces and two-dimensional images, including live data.

   :doc:`Get started <magicplot>` | `MagicPlot on GitHub <https://github.com/ojdf/magicplot>`_

Features
--------

.. container:: mp-cards

   .. container:: mp-card

      **Interactive plots**

      Explore 1D lines and bars or 2D images with zoom, pan and colour maps.

   .. container:: mp-card

      **Live data**

      Update plot items as new samples or image frames arrive.

   .. container:: mp-card

      **Regions and analysis**

      Annotate plots, inspect regions of interest, and run analysis plugins.

   .. container:: mp-card

      **Transforms**

      Apply a configurable chain of transforms to plotted data.

Quick start
-----------

From a checkout, install MagicPlot and its dependencies:

.. code-block:: console

   python -m pip install .

Create a simple 2D plot:

.. code-block:: python

   import magicplot
   import numpy as np

   app = magicplot.pyqtgraph.mkQApp()
   window = magicplot.MagicPlot()
   image = np.arange(600).reshape(20, 30)
   window.plot(image)
   window.show()
   app.exec_()

The ``demos/`` directory in the `MagicPlot repository
<https://github.com/ojdf/magicplot>`_ contains live 1D and 2D examples.

Documentation
-------------

* :doc:`magicplot` - plotting, styles and the widget API.
* :doc:`analysis` - built-in and custom analysis.
* :doc:`transforms` - transform plugins.
* :doc:`shapes` - annotations and regions of interest.

MagicPlot and DAO
-----------------

MagicPlot is used in the `Durham Adaptive Optics (DAO)
<https://github.com/Durham-Adaptive-Optics/>`_ ecosystem. The `daoShmViewer
<https://github.com/Durham-Adaptive-Optics/daoTools/blob/main/gui/daoShmViewer.py>`_
in daoTools embeds MagicPlot to display shared-memory data.

* `daoBase repository <https://github.com/Durham-Adaptive-Optics/daoBase>`_ and
  `daoBase documentation <https://daobase.readthedocs.io/en/latest/>`_
* `daoTools repository <https://github.com/Durham-Adaptive-Optics/daoTools>`_ and
  `daoTools documentation <https://daotools.readthedocs.io/en/latest/>`_
* `daoShmViewer documentation <https://daotools.readthedocs.io/en/latest/gui.html#daoshmviewer>`_

Authors and maintenance
-----------------------

MagicPlot was created by Ollie Farley and is maintained by `David Barr
<https://github.com/davetbarr>`_. Both are credited in the project metadata
and licence.

.. toctree::
   :maxdepth: 2
   :hidden:
   :caption: User guide

   magicplot
   analysis
   transforms
   shapes

Indices
-------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
