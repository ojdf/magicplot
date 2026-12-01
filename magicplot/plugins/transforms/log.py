import numpy

from magicplot.transformPlugins import TransformPlugin


class Plugin(TransformPlugin):

    def __init__(self):
        TransformPlugin.__init__(self, params={'base (not currently implemented)':10},
                name='Log')

    def transform(self):
        if isinstance(self.data, (tuple, list)) and len(self.data) == 2:
            x_data, y_data = self.data
            return numpy.column_stack((x_data, numpy.log10(y_data)))
        if (isinstance(self.data, numpy.ndarray) and self.data.ndim == 2
                and self.data.shape[1] == 2):
            return numpy.column_stack(
                (self.data[:, 0], numpy.log10(self.data[:, 1])))
        return numpy.log(self.data)
