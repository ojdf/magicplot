.. _analysis:

Analysis
========

Use the analysis pane to calculate results from plotted data. Right-click the
plot and choose **Show... > Analysis** to open it.

Code analysis
-------------

1. Right-click the plot and select **Show... > Analysis**, then choose the
   **Code** tab.
2. Select **Activate Analysis** before plotting data, or update the plot after
   activation. The code runs when plot data is updated; editing the code alone
   does not run it. The result appears in the box to the right.
3. Edit the example to perform your own calculation. Assign the result to
   ``output``:

   .. code-block:: python

      # Mean of the y values (1D) or image pixels (2D)
      values = data[1] if isinstance(data, (tuple, list)) else data
      output = numpy.mean(values)

For 1D plots, ``data`` is a pair of x and y arrays. Enabling **Region of
Interest** limits these arrays to the selected x range. For 2D plots, ``data``
is the image array. ``numpy`` is available without an import; ``params`` is a
dictionary of plugin parameters, and ``self`` is the plugin instance. Code
that does not assign ``output``, or that raises an exception, displays an error
instead of a result.

.. warning::

   The Code tab executes Python with the application's full permissions. Only
   run code you trust.

Analysis plugin ``run()`` methods, including Code, execute in a worker thread.
Do not access Qt widgets from analysis code; treat ``data`` and ``params`` as
inputs.

Writing analysis plugins
------------------------

.. automodule:: magicplot.analysisPlugins
    :members:
    :undoc-members:
    :show-inheritance:
