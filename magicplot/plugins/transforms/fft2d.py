import numpy

from magicplot.transformPlugins import TransformPlugin


class Plugin(TransformPlugin):

    def __init__(self):
        TransformPlugin.__init__(self, params={},
                name='2d Fourier Transform')

    def transform(self):
        is_1d = (
            isinstance(self.data, (tuple, list)) and len(self.data) == 2)
        if (isinstance(self.data, numpy.ndarray) and self.data.ndim == 2
                and self.data.shape[1] == 2):
            is_1d = True
        if is_1d:
            raise ValueError('Only works with 2D plots')
        return abs(numpy.fft.fftshift(numpy.fft.fft2(self.data)))
