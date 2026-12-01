"""
================
Analysis Plugins
================

Analysis plugins use data that is currently plotted in the MagicPlot. To write a
plugin, simply create a class ``Plugin`` that inherits the base class
``AnalysisPlugin`` and provide at the minimum an ``__init__`` and a ``run()``
function. In the ``__init__`` function any parameters that the analysis routine
requires and their defualt values should be set as a dictionary, and the name of
the plugin should be set. This is done by calling ``__init__`` on the base
class::

    class Plugin(AnalysisPlugin):
        def __init__(self):
            AnalysisPlugin.__init__(params={'param1': param1, 'param2': param2},
                name='MyPlugin')

Import ``AnalysisPlugin`` from ``magicplot.analysisPlugins`` and explicitly
import the modules used by each plugin.

The ``run()`` method of your plugin should take ``self.data`` and return some
data, this will be displayed in the output box in the analysis pane. You can get
any required parameters from ``self.params``, which is a dictionary of current
parameter values::

    def run(self):
        input = self.data
        param1, param2 = self.params['param1'], self.params['param2']
        output = doSomeAnalysis(input, param1, param2)
        return output

Place ``MyPlugin.py`` into the ``MagicPlot/plugins/analysis`` directory and it
will be autodetected by MagicPlot. Plugin ``run()`` methods execute in a worker
thread and must not access Qt widgets; treat ``self.data`` and ``self.params``
as inputs.

See the example plugins in the analysis plugins directory for more information.
"""
# Try importing PyQt5, if not fall back to PyQt4
try:
    from PyQt5 import QtCore, QtGui, QtWidgets, uic
    PYQTv = 5
except ImportError:
    from PyQt4 import QtCore, QtGui, uic
    QtWidgets = QtGui
    PyQTv = 4
import logging
import threading

class AnalyserEmitter(QtCore.QObject):
    sigAnalysisFinished = QtCore.pyqtSignal(int, object)
    
class Analyser(QtCore.QRunnable):
    """Run one immutable snapshot of analysis inputs."""

    def __init__(self, generation, pluginInputs):
        super(Analyser, self).__init__()
        self.generation = generation
        self.pluginInputs = pluginInputs
        self.emitter = AnalyserEmitter()

    def run(self):
        output = self.runPlugins()
        self.emitter.sigAnalysisFinished.emit(self.generation, output)

    def runPlugins(self):
        outputDict = []
        for plugin, data, params in self.pluginInputs:
            with plugin._executionLock:
                plugin.data = data
                plugin.params = params
                try:
                    outputDict.append(plugin.run())
                except Exception as error:
                    logging.exception(
                        "Analysis plugin %s failed", plugin.name)
                    outputDict.append(str(error))
        return outputDict

class AnalysisPlugin(QtWidgets.QWidget):
    """
    Base class for analysis plugins for MagicPlot.
    """

    def __init__(self, params=None, name='Plugin'):
        super(AnalysisPlugin, self).__init__()
        self.params = dict(params or {})
        self.name = name
        self._executionLock = threading.RLock()

    def setData(self, data):
        with self._executionLock:
            self.data = data

    def setParams(self):
        values = {
            name: box.value()
            for name, box in self.paramBoxList.items()
        }
        with self._executionLock:
            self.params.update(values)

    def run(self):
        """
        ``self.data`` is what is displayed in the MagicPlot window,
        either ``(x,y)`` for 1D or ``array(N,N)`` for 2D

        Whatever is returned is displayed in the output QTextBox
        """
        return

    def generateUi(self):
        self.layout = QtWidgets.QGridLayout()
        self.paramBoxList = {}
        for i in self.params.keys():
            label = QtWidgets.QLabel(i)
            box = QtWidgets.QDoubleSpinBox()
            box.setValue(self.params[i])
            box.valueChanged.connect(self.setParams)
            self.paramBoxList[i] = box
            self.layout.addWidget(label)
            self.layout.addWidget(box)
        self.outputBox = QtWidgets.QTextEdit()
        self.layout.addWidget(self.outputBox, 0, 1, 2*len(self.params), 1)
        self.setLayout(self.layout)

    def setOutput(self, output):
        self.outputBox.setText(str(output))
