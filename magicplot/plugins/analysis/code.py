import numpy
from PyQt5 import QtWidgets

from magicplot.analysisPlugins import AnalysisPlugin


DEFAULT_CODE = (
    "# Mean of the y values (1D) or image pixels (2D)\n"
    "values = data[1] if isinstance(data, (tuple, list)) else data\n"
    "output = numpy.mean(values)"
)


class Plugin(AnalysisPlugin):

    def __init__(self):
        AnalysisPlugin.__init__(self, params={'code': DEFAULT_CODE},
            name='Code')

    def generateUi(self):
        """
        overwrite this method as it's different to all the others
        """
        self.layout = QtWidgets.QGridLayout()
        self.codeBox = QtWidgets.QTextEdit()
        self.codeBox.setPlainText(self.params['code'])
        self.codeBox.textChanged.connect(self.setParams)
        self.outputBox = QtWidgets.QTextEdit()
        self.layout.addWidget(self.codeBox, 0,0)
        self.layout.addWidget(self.outputBox, 0, 1)
        self.setLayout(self.layout)

    def setParams(self):
        """
        overwrite this one as well
        """
        code = str(self.codeBox.toPlainText())
        with self._executionLock:
            self.params['code'] = code

    def run(self):
        namespace = {
            'data': self.data,
            'numpy': numpy,
            'params': dict(self.params),
            'self': self,
        }
        exec(self.params['code'], namespace, namespace)
        if 'output' not in namespace:
            raise ValueError("Analysis code must assign a value to 'output'")
        return namespace['output']