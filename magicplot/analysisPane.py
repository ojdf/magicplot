from __future__ import division
import copy
import importlib.util
import os
# SRC_PATH = os.path.dirname(os.path.abspath(__file__))
# os.system("pyuic4 {0}/analysisPane.ui > {0}/analysisPane_ui.py".format(SRC_PATH))
# Try importing PyQt5, if not fall back to PyQt4
try:
    from PyQt5 import QtCore, QtGui, QtWidgets, uic
    PYQTv = 5
except ImportError:
    from PyQt4 import QtCore, QtGui, uic
    QtWidgets = QtGui
    PyQTv = 4

from .analysisPlugins import AnalysisPlugin, Analyser
# from . import pyqtgraph
import pyqtgraph

import logging

import numpy

PATH = os.path.dirname(os.path.abspath(__file__))

class AnalysisPane(QtWidgets.QWidget):
    
    runPluginSignal = QtCore.pyqtSignal(object)

    def __init__(self, parent=None, view=None, item=None):
        super(AnalysisPane, self).__init__(parent)
        self.getPluginList()
        self.setupUi()
        self._analysisGeneration = 0
        self._analysisRunning = False
        self._pendingAnalysis = None
        self.runPluginSignal.connect(self.updateData)
        self.data = None
        self.active = False

        # get a reference to the magicplot
        self.mplot = parent

    def setupUi(self):
        self.layout = QtWidgets.QVBoxLayout()
        self.regionCheckbox = QtWidgets.QCheckBox('Region of Interest')
        self.regionCheckbox.toggled.connect(self.toggleRegion)
        self.activeCheckbox = QtWidgets.QCheckBox('Activate Analysis')
        self.activeCheckbox.toggled.connect(self.checkActiveHandler)
        self.tabWidget = QtWidgets.QTabWidget()
        for i in self.pluginList:
            i.generateUi()
            self.tabWidget.addTab(i, i.name)
        self.layout.addWidget(self.activeCheckbox)
        self.layout.addWidget(self.regionCheckbox)
        self.layout.addWidget(self.tabWidget)
        self.setLayout(self.layout)

    def checkActiveHandler(self, checked):
        self.active = checked
        if not checked:
            self._analysisGeneration += 1
            self._pendingAnalysis = None

    def updateData(self, data):
        if self.active:
            if data is not None:
                self.data = data
            if self.data is None:
                return

            pluginData = self.data
            if (self.mplot.plotMode == 1 and hasattr(self, 'region')
                    and self.region.isVisible()):
                x_data = numpy.asarray(self.data[0])
                finite_x = x_data[numpy.isfinite(x_data)]
                if finite_x.size:
                    bounds = (numpy.min(finite_x), numpy.max(finite_x))
                    self.region.setBounds(bounds)
                    pluginData = self.region.setData(self.data)

            for i in self.pluginList:
                i.setData(pluginData)
            self.runPlugins()

    def runPlugins(self):
        if not self.active:
            return

        plugin_inputs = []
        for plugin in self.pluginList:
            plugin.setParams()
            with plugin._executionLock:
                plugin_inputs.append((
                    plugin,
                    copy.deepcopy(plugin.data),
                    copy.deepcopy(plugin.params)))

        self._analysisGeneration += 1
        self._pendingAnalysis = (
            self._analysisGeneration, plugin_inputs)
        self._startNextAnalysis()

    def _startNextAnalysis(self):
        if self._analysisRunning or self._pendingAnalysis is None:
            return
        generation, plugin_inputs = self._pendingAnalysis
        self._pendingAnalysis = None
        self._analysisRunning = True
        analyser = Analyser(generation, plugin_inputs)
        analyser.emitter.sigAnalysisFinished.connect(
            self._analysisFinished)
        QtCore.QThreadPool.globalInstance().start(analyser)

    def _analysisFinished(self, generation, output):
        self._analysisRunning = False
        if self.active and generation == self._analysisGeneration:
            self.updateOutput(output)
        self._startNextAnalysis()

    def updateOutput(self, outputDict):
        for i,j in zip(outputDict, self.pluginList):
            j.setOutput(i)

    def getPluginList(self):
        self.pluginList = []
        path = os.path.join(PATH, 'plugins', 'analysis')
        for filename in sorted(os.listdir(path)):
            if not filename.endswith('.py') or filename == '__init__.py':
                continue

            fname = os.path.join(path, filename)
            module_name = '{}.plugins.analysis.{}'.format(
                __package__, os.path.splitext(filename)[0])
            spec = importlib.util.spec_from_file_location(module_name, fname)
            if spec is None or spec.loader is None:
                raise ImportError("Cannot load analysis plugin {}".format(fname))
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                plugin_class = getattr(module, 'Plugin')
                if not issubclass(plugin_class, AnalysisPlugin):
                    raise TypeError(
                        "{}.Plugin must inherit AnalysisPlugin".format(fname))
                self.pluginList.append(plugin_class())
            except Exception:
                logging.exception("Failed to load analysis plugin %s", fname)
                raise

    def toggleRegion(self, checked):
        # make sure we're in 1D plotMode!
        if not checked:
            if hasattr(self, 'region'):
                self.region.setVisible(False)
            self.updateData(None)
            return

        if (self.mplot.plotMode != 1 or self.data is None
                or not isinstance(self.data, (tuple, list))
                or len(self.data) != 2):
            self.regionCheckbox.setChecked(False)
            return
        x_data = numpy.asarray(self.data[0])
        finite_x = x_data[numpy.isfinite(x_data)]
        if finite_x.size == 0:
            self.regionCheckbox.setChecked(False)
            return
        bounds = (numpy.min(finite_x), numpy.max(finite_x))
        self.region.blockSignals(True)
        self.region.setBounds(bounds)
        self.region.setRegion(bounds)
        self.region.blockSignals(False)
        self.region.setVisible(True)
        self.updateData(None)

    def initRegion(self, view):
        if hasattr(self, 'region') and self.region.scene() is not None:
            self.region.scene().removeItem(self.region)
        self.region = Region()
        self.region.setVisible(False)
        self.region.sigRegionChanged.connect(
            lambda: self.updateData(None))
        view.addItem(self.region)

class Region(pyqtgraph.LinearRegionItem):

    def __init__(self):
        super(Region, self).__init__()

    def setData(self, data):
        x1, x2 = self.getRegion()
        x_data = numpy.asarray(data[0])
        y_data = numpy.asarray(data[1])
        if x_data.shape != y_data.shape:
            raise ValueError("Region x and y data must have matching shapes")
        lower, upper = sorted((x1, x2))
        selected = (x_data >= lower) & (x_data <= upper)
        self.data = [x_data[selected], y_data[selected]]
        return self.data
