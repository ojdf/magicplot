from scipy.stats import linregress

import numpy

from magicplot.analysisPlugins import AnalysisPlugin


class Plugin(AnalysisPlugin):

    def __init__(self):
        AnalysisPlugin.__init__(self, params={},
                name='Gradient')

    def run(self):
        if isinstance(self.data, (tuple, list)) and len(self.data) == 2:
            x_data, y_data = self.data
        elif (isinstance(self.data, numpy.ndarray) and self.data.ndim == 2
                and self.data.shape[1] == 2):
            x_data, y_data = self.data[:, 0], self.data[:, 1]
        else:
            raise ValueError('Only works with 1D plots')

        slope, intercept, rvalue, pvalue, stderr = linregress(
            x_data, y_data)

        return {'Gradient': slope, 'Intercept': intercept,
                'Standard Error': stderr}
