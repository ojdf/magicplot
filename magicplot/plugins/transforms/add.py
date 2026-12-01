import numpy

from magicplot.transformPlugins import TransformPlugin


class Plugin(TransformPlugin):

    def __init__(self):
        TransformPlugin.__init__(self, params={'add':1},
                name='add')

    def transform(self):
        if isinstance(self.data, (tuple, list)) and len(self.data) == 2:
            x_data, y_data = self.data
            return numpy.column_stack(
                (x_data, y_data + self.params['add']))
        if (isinstance(self.data, numpy.ndarray) and self.data.ndim == 2
                and self.data.shape[1] == 2):
            return numpy.column_stack(
                (self.data[:, 0], self.data[:, 1] + self.params['add']))
        return self.data + self.params['add']
