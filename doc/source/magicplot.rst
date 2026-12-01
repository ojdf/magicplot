.. _magicplot:

MagicPlot
_________


The Magic Plot is the main widget, which everything else revolves. At its heart is a customised pyqtgraph plotting widget, which plots 1-d or 2-d data sets fast. Around this is an interface to analysis routines, transforms, annotations and regions of interest.

Plot style controls
-------------------

Right-click a 2D plot and use the **Color Map** submenu to choose any of the
built-in pyqtgraph colour maps. The selected map is also used by the histogram
colour bar.

On macOS, plot context menus use Qt's Fusion style to avoid unresponsive
hover highlighting and submenus in the native Qt menu style. Other widgets
keep the application's existing style.

Right-click a 1D plot and use **1D Plot Style** to switch the most recently
plotted trace between **Line** and **Bars**. Bar widths are inferred from the
spacing of the trace's x values and update when the data changes. The same
styles are available from the returned data item:

.. code-block:: python

   item = plot_widget.plot(x, y)
   item.setType('bar')
   item.setType('line')

The supported data-item styles are ``'line'``, ``'bar'`` and ``'scatter'``.

Two-column arrays are treated as 1D x/y data by default. To plot a two-column
image, select image mode explicitly:

.. code-block:: python

   plot_widget.plot(image, plotMode=2)

Set ``plotMode=1`` to explicitly select 1D plotting.

For an empty image item created with ``getImageItem()``, the view fits the
first image when it arrives. Later image updates do not reset the view, so
manual zoom and pan are preserved.

Histogram levels
----------------

The histogram's **Auto Levels** option adjusts image levels for each new
frame. Changing the histogram selection or its Min and Max values disables
automatic levels and keeps the selected range on subsequent frames. Re-enable
**Auto Levels** to resume automatic adjustment.

.. automodule:: magicplot.magicplot
    :members:
    :undoc-members:
    :show-inheritance:
