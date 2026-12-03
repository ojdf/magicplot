import os
# Try importing PyQt5, if not fall back to PyQt4
try:
    from PyQt5 import QtCore, QtGui, QtWidgets, uic
    PYQTv = 5
except (ImportError, RuntimeError):
    from PyQt4 import QtCore, QtGui, uic
    QtWidgets = QtGui
    PyQTv = 4

# from . import shapeDrawer
from .grid import Grid

class ShapeContainer(QtCore.QAbstractListModel):


    def __init__(self, parent):
        super(ShapeContainer, self).__init__(parent)
        self.parent = parent
        self.shapeList = []

    def rowCount(self, index=QtCore.QModelIndex()):
        if index.isValid():
            return 0
        return len(self.shapeList)

    def data(self, index, role):
        if role!=QtCore.Qt.DisplayRole:
            return None

        if not index.isValid() or index.row() >= len(self.shapeList):
            return None

        return getShapeName(self.shapeList[index.row()])

    def append(self, shape):
        row = len(self.shapeList)
        self.beginInsertRows(QtCore.QModelIndex(), row, row)
        self.shapeList.append(shape)
        self.endInsertRows()

    def removeShape(self, index):
        row = index.row()
        if row < 0 or row >= len(self.shapeList):
            return
        self.beginRemoveRows(QtCore.QModelIndex(), row, row)
        shape = self.shapeList.pop(index.row())
        shape.setVisible(False)
        scene = shape.scene()
        if scene is not None:
            scene.removeItem(shape)
        self.endRemoveRows()

    def clearShapes(self):
        if not self.shapeList:
            return
        self.beginRemoveRows(
            QtCore.QModelIndex(), 0, len(self.shapeList) - 1)
        for i in self.shapeList:
            i.setVisible(False)
            scene = i.scene()
            if scene is not None:
                scene.removeItem(i)
        self.shapeList = []
        self.endRemoveRows()

    def updateView(self):
        if self.shapeList:
            self.dataChanged.emit(
                self.index(0), self.index(len(self.shapeList) - 1))

    def __getitem__(self, index):
        return self.shapeList[index]

def getShapeName(shape):
    """
    Helper function to provide a description of a Qt QGraphics shape

    Parameters:
        shape (QtGui.QGraphics shape): The shape to describe

    Returns
        str: A name describing that shape
    """

    if type(shape)==QtWidgets.QGraphicsRectItem:
        r = shape.rect()
        return "Rectangle @ ({:.1f}, {:.1f}), size: ({:.1f}, {:.1f})".format(
                r.x(), r.y(), r.width(), r.height()
                )
    elif type(shape)==QtWidgets.QGraphicsLineItem:
        l = shape.line()
        return "Line @ ({:.1f}, {:.1f}) to ({:.1f}, {:.1f})".format(
                l.x1(), l.y1(), l.x2(), l.y2()
                )
    elif type(shape)==Grid:
        r = shape.outRect.rect()
        nRows = shape.nRows
        nColumns = shape.nColumns
        return "Grid @ ({:.1f}, {:.1f}), Rows: {:d}, Columns: {:d}".format(
                r.x(), r.y(), nRows, nColumns
                )
    elif type(shape)==QtWidgets.QGraphicsEllipseItem:
        c = shape.rect()
        center = c.center()
        radius = c.width()/2
        return "Elipse @ Center ({:.1f}, {:.1f}), Radius {:.1f}".format(
                center.x(), center.y(), radius)
    else:
        return "Unkown Shape"
