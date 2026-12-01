"""
=================
Transform Plugins
=================

Transform plugins act on data before it is plotted. To write a transform plugin,
create a class ``Plugin`` that inherits the base class ``TransformPlugin`` and
provide an ``__init__`` and a ``run()`` function.

In the ``__init__`` function call the ``__init__`` of the base class, and
provide parameters and default values as a dictionary, as well as a name for the
plugin::

    from magicplot.transformPlugins import TransformPlugin
    import numpy

    class Plugin(TransformPlugin):
        def __init__(self):
            TransformPlugin.__init__(
                params={'param1': param1, 'param2': param2},
                name ='MyTransform')

Import any modules used by the plugin and import ``TransformPlugin`` from
``magicplot.transformPlugins``. The ``params`` can be changed by the user
through the transforms dialog.

The ``run()`` method should take ``self.data`` as an input and return the
transformed data. Any parameters can be obtained from ``self.params``::

    def run(self):
        input = self.data
        param1, param2 = self.params['param1'], self.params['param2']
        output = transform(input, param1, param2)
        return output

Place the file containing the class into the ``MagicPlot/plugins/transforms``
directory and it will be autodetected by MagicPlot.

See the example plugins in the transforms directory for more information.
"""

import importlib.util
import logging
# Try importing PyQt5, if not fall back to PyQt4
try:
    from PyQt5 import QtCore, QtGui, QtWidgets, uic
    PYQTv = 5
except ImportError:
    from PyQt4 import QtCore, QtGui, uic
    QtWidgets = QtGui
    PyQTv = 4
# from PyQt4 import QtGui, QtCore
import os
PATH = os.path.dirname(os.path.abspath(__file__))

class TransformPlugin(QtCore.QObject):
    """
    Base class for transform plugins for MagicPlot
    """
    def __init__(self, params=None, name='Plugin'):
        super(TransformPlugin, self).__init__()
        self.params = dict(params or {})
        self.name = name

    def setData(self, data):
        self.data = data

    def setParams(self, params=None):
        for i in self.paramBoxList.keys():
            self.params[i] = self.paramBoxList[i].value()

    def transform(self):
        raise NotImplementedError(
            "Transform plugins must implement transform()")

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

class TransformDialog(QtWidgets.QDialog):
    """
    Dialog that shows available transforms in a QListView, and active
    transforms in another. Transforms are applied from top to bottom
    in the QListView.

    Transforms can be applied to data in any order by dragging and
    dropping.
    """

    def __init__(self, tList=None, aList=None):
        super(TransformDialog, self).__init__()
        self.setupUi(tList, aList)

    def setupUi(self, tList, aList):
        self.layout = QtWidgets.QGridLayout()
        self.tViewLabel = QtWidgets.QLabel('Available Transforms')
        self.activeViewLabel = QtWidgets.QLabel('Applied Transforms')
        self.layout.addWidget(self.tViewLabel, 0,0)
        self.layout.addWidget(self.activeViewLabel, 0, 1)
        self.tList = TransformListView(parent=self)
        self.aList = ActiveTransformListView(parent=self)
        self.layout.addWidget(self.tList, 1,0)
        self.layout.addWidget(self.aList, 1,1)
        self.setLayout(self.layout)
        self.plugin_classes = {}
        self.getTransforms()

    def getTransforms(self):
        """
        Search the directory './plugins/transforms' for plugins and add them
        to the list
        """
        self.plugin_dict = {}
        self.plugin_classes = {}
        path = os.path.abspath(os.path.join(PATH, './plugins/transforms'))
        for filename in sorted(os.listdir(path)):
            if not filename.endswith('.py') or filename == '__init__.py':
                continue

            fname = os.path.join(path, filename)
            module_name = '{}.plugins.transforms.{}'.format(
                __package__, os.path.splitext(filename)[0])
            spec = importlib.util.spec_from_file_location(module_name, fname)
            if spec is None or spec.loader is None:
                raise ImportError("Cannot load transform plugin {}".format(fname))
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                plugin_class = getattr(module, 'Plugin')
                if not issubclass(plugin_class, TransformPlugin):
                    raise TypeError(
                        "{}.Plugin must inherit TransformPlugin".format(fname))
                plugin = plugin_class()
            except Exception:
                logging.exception("Failed to load transform plugin %s", fname)
                raise
            if plugin.name in self.plugin_dict:
                raise ValueError(
                    "Duplicate transform plugin name: {}".format(plugin.name))
            self.plugin_dict[plugin.name] = plugin
            self.plugin_classes[plugin.name] = plugin_class
            self.tList.addItem(plugin.name)

class TransformListView(QtWidgets.QListWidget):
    """
    List view showing transforms, can be dragged and dropped to active
    transform ListView
    """
    def __init__(self, parent=None):
        super(TransformListView, self).__init__(parent)
        self.setDragEnabled(True)
        self.setDropIndicatorShown(True)

    # def dragEnterEvent(self, event):
    #     if event.mimeData().hasFormat("text/plain"):
    #         event.setDropAction(QtCore.Qt.MoveAction)
    #         event.accept()
    #     else:
    #         event.ignore()

    # def startDrag(self, event):
    #     index = self.indexAt(event.pos())
    #     if not index.isValid():
    #         return

    #     mimeData = QtCore.QMimeData()
    #     mimeData.setText(str(index.row()))

    #     drag = QtGui.QDrag(self)
    #     drag.setMimeData(mimeData)

    #     result = drag.exec_(QtCore.Qt.MoveAction)

    # def mouseMoveEvent(self, event):
    #     self.startDrag(event)

class ActiveTransformListView(QtWidgets.QListWidget):
    """
    List view showing active transforms
    """
    def __init__(self, parent=None):
        super(ActiveTransformListView, self).__init__(parent)
        self.setDropIndicatorShown(True)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QtWidgets.QAbstractItemView.DragDrop)
        self.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)

        # connect double click to remove plugin, click
        # to bring up param dialog
        # self.itemClicked.connect(self.openParamDialog)
        self.customContextMenuRequested.connect(self.showContextMenu)

    def dropEvent(self, event):
        if event.source() != self:
            super(ActiveTransformListView, self).dropEvent(event)
        else:
            event.ignore()

    def removeItem(self):
        for i in self.selectedItems():
            self.takeItem(self.row(i))

    def openParamDialog(self):
        item = self.currentItem()
        if item is None:
            return
        plugin = self.parent().plugin_dict[item.text()]
        if plugin.params != {}:
            dialog = ParamDialog(plugin)
            dialog.exec_()

    def showContextMenu(self, pos):
        globalpos = self.mapToGlobal(pos)
        item = self.itemAt(pos)
        if item is not None:
            self.setCurrentItem(item)
        contextMenu = QtWidgets.QMenu(self)
        delete_action = QtWidgets.QAction('Delete', self)
        delete_action.setEnabled(item is not None)
        delete_action.triggered.connect(self.removeItem)
        contextMenu.addAction(delete_action)
        paramdialog_action = QtWidgets.QAction('Parameters', self)
        paramdialog_action.setEnabled(
            item is not None
            and bool(self.parent().plugin_dict[item.text()].params))
        paramdialog_action.triggered.connect(self.openParamDialog)
        contextMenu.addAction(paramdialog_action)
        contextMenu.exec_(globalpos)

# class TransformList(QtCore.QAbstractListModel):
#     """
#     Model for TransformListView and ActiveTransformListView
#     """
#     def __init__(self, parent):
#         super(TransformList, self).__init__(parent)
#         self.parent = parent
#         self.tList = []

#     def rowCount(self, parent=QtCore.QModelIndex()):
#         if parent.isValid(): return 0
#         return len(self.tList)

#     def flags(self, index):
#         if index.isValid():
#             return QtCore.Qt.ItemIsSelectable| \
#                     QtCore.Qt.ItemIsDragEnabled| \
#                     QtCore.Qt.ItemIsEnabled
#         return QtCore.Qt.ItemIsSelectable|QtCore.Qt.ItemIsDragEnabled| \
#                 QtCore.Qt.ItemIsDropEnabled|QtCore.Qt.ItemIsEnabled

#     def data(self, index, role=QtCore.Qt.DisplayRole):
#         if not index.isValid(): return QtCore.QVariant()
#         if role == QtCore.Qt.DisplayRole: return self.tList[index.row()].name
#         elif role == QtCore.Qt.UserRole:
#             plugin = self.tList[index.row()]
#             return plugin
#         return QtCore.QVariant()

#     def setData(self, index, value, role=QtCore.Qt.EditRole):
#         if not index.isValid() or role!=QtCore.Qt.DisplayRole: return False

#         self.tList[index.row()]=value.name
#         self.dataChanged.emit(index,index)
#         return True

#     def append(self, transform):
#         self.beginInsertRows(QtCore.QModelIndex(), 0, 0)
#         self.tList.append(transform)
#         self.endInsertRows()

#     def insertRows(self, row, count, parent=QtCore.QModelIndex(), plugin=None):
#         if parent.isValid(): return False

#         beginRow=max(0,row)
#         endRow=min(row+count-1,len(self.tList))

#         self.beginInsertRows(parent, beginRow, endRow)

#         for i in xrange(beginRow, endRow+1): self.tList.insert(i,plugin)

#         self.endInsertRows()
#         return True

#     def removeRows(self, row, count, parent=QtCore.QModelIndex()):
#         if parent.isValid(): return False
#         if row >= len(self.tList) or row+count <=0: return False

#         beginRow = max(0,row)
#         endRow = min(row+(count-1), len(self.tList)-1)

#         self.beginRemoveRows(parent, beginRow, endRow)

#         for i in range(beginRow, endRow+1): self.tList.pop(i)

#         self.endRemoveRows()
#         return True

#     def clear(self):
#         count = self.rowCount()
#         self.removeRows(0,count)

#     def __getitem__(self, index):
#         return self.tList[index]

#     def getTransforms(self):
#         """
#         Search the directory './plugins/transforms' for plugins and add them
#         to the list
#         """
#         path = os.path.abspath(os.path.join(PATH, './plugins/transforms'))
#         for i in os.listdir(path):
#             fname = os.path.join(path, i)
#             with open(fname, 'r') as f:
#                 exec(f.read(), globals())
#                 plugin = Plugin()
#                 self.append(plugin)

#     def dropMimeData(self, data, action, row, column, parent):
#         tListRow = int(data.data("text/plain"))
#         plugin = copy.copy(self.parent[tListRow])
#         if action == QtCore.Qt.CopyAction:
#             if row == -1:
#                 self.append(plugin)
#             else:
#                 self.insertRows(row, 1, plugin=plugin)
#             return True
#         else: return False

class ParamDialog(QtWidgets.QDialog):
    """
    Dialog to get user defined parameters for a particular
    plugin in the active plugins list

    Parameters:
        plugin (TransformPlugin): The selected plugin whose parameters
            you want to change.
    """
    def __init__(self, plugin):
        super(ParamDialog, self).__init__()
        self.plugin=plugin
        self.setupUi()

    def setupUi(self):
        """
        Generates the Ui of the dialog by calling the generateUi()
        method of the plugin
        """
        self.plugin.generateUi()
        self.setLayout(self.plugin.layout)


if __name__ == '__main__':
    app = QtGui.QApplication([])
    tList = TransformList(None)
    aList = TransformList(None)
    Dialog = TransformDialog(tList=tList, aList=aList)
    Dialog.show()
    try:
        __IPYTHON__
    except NameError:
        __IPYTHON__=False

    if (sys.flags.interactive != 1) or not hasattr(QtCore, 'PYQT_VERSION'):
        if not __IPYTHON__:
            QtGui.QApplication.instance().exec_()
