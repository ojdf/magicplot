"""
Example Analysis Plugin - average
_________________________________

This simple plugin takes the average of whatever data is plotted in the
MagicPlot window.
"""
import numpy

from magicplot.analysisPlugins import AnalysisPlugin


class Plugin(AnalysisPlugin):

    def __init__(self):
        """
        Set the ``params`` and ``name``, here there are no parameters required
        so we set params to an empty dict.
        """
        AnalysisPlugin.__init__(self, params={},
            name='Average')

    def run(self):
        """
        Return the mean y value for 1D data, or pixel value for an image.
        """
        if isinstance(self.data, (tuple, list)) and len(self.data) == 2:
            values = self.data[1]
        elif (isinstance(self.data, numpy.ndarray) and self.data.ndim == 2
                and self.data.shape[1] == 2):
            values = self.data[:, 1]
        else:
            values = self.data
        return numpy.average(values)

