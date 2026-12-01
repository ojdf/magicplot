from __future__ import division

import copy
import logging
import traceback

try:
    from PyQt5 import QtCore, QtWidgets
except ImportError:
    from PyQt4 import QtCore, QtGui
    QtWidgets = QtGui

from . import transformPlugins


class Transformer(QtCore.QObject):
    """Controls transformation of data using MagicPlot transform plugins."""

    sigActiveToggle = QtCore.pyqtSignal(bool)
    sigTransformFinished = QtCore.pyqtSignal(object, int, object, str)

    def __init__(self):
        super(Transformer, self).__init__()
        self.dialog = transformPlugins.TransformDialog()
        self.active = False
        self._workerEmitter = WorkerEmitter(self)
        self._workerEmitter.sigWorkerFinished.connect(self._relayWorkerResult)
        self.initContextMenu()

    def initContextMenu(self):
        """Create the right-click menu for transform controls."""
        self.transMenu = QtWidgets.QMenu('Transforms')
        runTransforms = QtWidgets.QAction('Activate Transforms', self)
        runTransforms.setCheckable(True)
        runTransforms.toggled.connect(self.toggleRunning)
        self.transMenu.addAction(runTransforms)
        openDialog = QtWidgets.QAction('Open Transforms dialog', self)
        openDialog.triggered.connect(self.openDialog)
        self.transMenu.addAction(openDialog)
        self.transMenu.addSeparator()

        self.quickTransforms = QtWidgets.QActionGroup(self)
        for row in range(self.dialog.tList.count()):
            name = self.dialog.tList.item(row).text()
            action = QtWidgets.QAction(name, self.quickTransforms)
            action.setData(name)
            self.transMenu.addAction(action)
        self.quickTransforms.triggered.connect(self.addFromContextMenu)

    def addFromContextMenu(self, action):
        """Replace the active chain with one quick transform."""
        activeCheck = self.transMenu.actions()[0]
        self.dialog.aList.clear()
        activeCheck.setChecked(False)
        self.dialog.aList.addItem(str(action.data()))
        activeCheck.setChecked(True)

    def transform(self, target, data, request_id):
        """Run a snapshot of the active transform chain for one plot item."""
        if not self.active:
            return

        chain = []
        for row in range(self.dialog.aList.count()):
            name = str(self.dialog.aList.item(row).text())
            plugin = self.dialog.plugin_dict.get(name)
            plugin_class = self.dialog.plugin_classes.get(name)
            if plugin is None or plugin_class is None:
                raise ValueError("Unknown transform plugin: {}".format(name))
            chain.append((plugin_class, copy.deepcopy(plugin.params)))

        worker = Transformer_Worker(
            self._workerEmitter, target, request_id,
            copy.deepcopy(data), chain)
        QtCore.QThreadPool.globalInstance().start(worker)

    def _relayWorkerResult(self, target, request_id, result, error):
        self.sigTransformFinished.emit(target, request_id, result, error)

    def openDialog(self):
        """Open the transform configuration dialog."""
        self.dialog.show()

    def toggleRunning(self, checked):
        """Handle the activate transforms menu option."""
        self.active = checked
        self.sigActiveToggle.emit(checked)


class WorkerEmitter(QtCore.QObject):
    sigWorkerFinished = QtCore.pyqtSignal(object, int, object, str)


class Transformer_Worker(QtCore.QRunnable):
    """Isolated transform request; it never reads widgets or shared job state."""

    def __init__(self, emitter, target, request_id, data, chain):
        super(Transformer_Worker, self).__init__()
        self.emitter = emitter
        self.target = target
        self.request_id = request_id
        self.data = data
        self.chain = chain

    def run(self):
        try:
            result = self.transform(self.data)
            error = ''
        except Exception:
            result = None
            error = traceback.format_exc()
        self.emitter.sigWorkerFinished.emit(
            self.target, self.request_id, result, error)

    def transform(self, data):
        """Apply the captured transform chain in order."""
        for plugin_class, params in self.chain:
            plugin = plugin_class()
            plugin.params = copy.deepcopy(params)
            plugin.setData(data)
            data = plugin.transform()
        return data
