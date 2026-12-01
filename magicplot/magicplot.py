import os
import sys
# SRC_PATH = os.path.dirname(os.path.abspath(__file__))
# os.system("pyuic4 {0}/magicPlot.ui > {0}/magicPlot_ui.py".format(SRC_PATH))

# Try importing PyQt5, if not fall back to PyQt4
try:
    from PyQt5 import QtCore, QtGui, QtWidgets, uic
    PYQTv = 5
except (ImportError, RuntimeError):
    from PyQt4 import QtCore, QtGui, uic
    QtWidgets = QtGui
    PyQTv = 4

PATH = os.path.dirname(os.path.abspath(__file__))
Ui_MagicPlot= uic.loadUiType(os.path.join(PATH,"magicPlot.ui"))[0]
# import magicPlot_ui
from . import shapeHolder, shapeDrawer, analysisPane, transforms, plugins

# from . import pyqtgraph
import pyqtgraph
import numpy
import logging

# set default colourmaps available
# pyqtgraph.graphicsItems.GradientEditorItem.Gradients = pyqtgraph.pgcollections.OrderedDict([
#     ('viridis', {'ticks': [(0.,  ( 68,   1,  84, 255)),
#                            (0.2, ( 65,  66, 134, 255)),
#                            (0.4, ( 42, 118, 142, 255)),
#                            (0.6, ( 32, 165, 133, 255)),
#                            (0.8, (112, 206,  86, 255)),
#                            (1.0, (241, 229,  28, 255))], 'mode':'rgb'}),
#     ('coolwarm', {'ticks': [(0.0, ( 59,  76, 192)),
#                             (0.5, (220, 220, 220)),
#                             (1.0, (180, 4, 38))], 'mode': 'rgb'}),
#     ('grey', {'ticks': [(0.0, (0, 0, 0, 255)),
#                         (1.0, (255, 255, 255, 255))], 'mode': 'rgb'}),
#         ])




############API STUFF##########

def plot(*args, **kwargs):
    """
    Helper function to produce a MagicPlot figure.

    Creates a new window to show data.

    All arguments are passed to MagicPlot.plot()

    Parameters:
        args
        kwargs

    Returns:
        MagicPlot window object
    """

    pyqtgraph.mkQApp()
    mplot = MagicPlot()
    item = mplot.plot(*args, **kwargs)
    mplot.show()
    # plots.append(mplot)
    # if (sys.flags.interactive != 1) or not hasattr(QtCore, 'PYQT_VERSION'):
    #     QtGui.QApplication.instance().exec_()
    return mplot

class MagicPlot(QtWidgets.QWidget, Ui_MagicPlot):
    """
    A MagicPlot widget that can be run in a window or embedded.

    Parameters:
        parent (Optional[QObject])

    Attributes:
        plotMode (int): 1 = 1D plot, 2 = 2D plot

        windowPlots (list): List of additional pop-up window plots created
            by plotting Regions of Interest

        plotItems (list): List of plotItems (MagicPlotDataItem) that are
            currently plotted in the window. Note: only 1 MagicPlotImageItem
            can exist at a time

        shapeDrawer (shapeDrawer.ShapeDrawer): controls drawing of shapes on the
            plot

        analysisPane (analysisPane.AnalysisPane): controls data analysis plugins

        transformer (transforms.Transformer): controls the application of
            transform plugins to the data

        histWidget (QWidget): QWidget containing histogram for image data, boxes
            for manually setting histogram and Auto-Levels checkbox

        hist (pyqtgraph.HistogramLUTItem): pyqtgraph histogram item

        showMenu (QMenu): context menu for showing histogram, analysis and
            shapes

        panBounds (bool): If True, locks the panning of the plot to the data.
            True by default.

    """
    dataUpdateSignal1d = QtCore.pyqtSignal(object)
    dataUpdateSignal2d = QtCore.pyqtSignal(object)

    def __init__(self, parent=None):
        super(MagicPlot, self).__init__(parent)
        self.windowPlots = []
        self.data = None
        self.setupUi(self)
        self.shapeDrawer = shapeDrawer.ShapeDrawer()
        self.shapeLayout.addWidget(self.shapeDrawer)
        self.analysisPane = analysisPane.AnalysisPane(parent=self)
        self.analysisLayout.addWidget(self.analysisPane)
        self.transformer = transforms.Transformer()
        self.transformer.sigTransformFinished.connect(
            self._applyTransformedData)
        self.dataUpdateSignal1d.connect(self.dataUpdateHandler)
        self.dataUpdateSignal2d.connect(self.dataUpdateHandler)

        self.setWindowTitle("MagicPlot")

        # Initialise HistogramLUTWidget
        self.histWidget = QtWidgets.QWidget()
        hist = pyqtgraph.HistogramLUTWidget()
        self.histWidget.maxLevelBox = QtWidgets.QDoubleSpinBox()
        self.histWidget.maxLevelBox.valueChanged.connect(self.setHistFromBoxes)
        self.histWidget.minLevelBox = QtWidgets.QDoubleSpinBox()
        self.histWidget.minLevelBox.valueChanged.connect(self.setHistFromBoxes)
        self.histWidget.maxLevelBox.setRange(-10000,10000)
        self.histWidget.minLevelBox.setRange(-10000,10000)
        self.histWidget.histToggle = QtWidgets.QCheckBox('Auto Levels')
        self.histWidget.histToggle.setChecked(True)
        self.histWidget.histToggle.toggled.connect(self.activateHistogram)
        self.hist = hist.item
        boxLayout = QtWidgets.QGridLayout()
        boxLayout.addWidget(QtWidgets.QLabel('Max'), 0, 0)
        boxLayout.addWidget(self.histWidget.maxLevelBox, 0, 1)
        boxLayout.addWidget(QtWidgets.QLabel('Min'), 1, 0)
        boxLayout.addWidget(self.histWidget.minLevelBox, 1, 1)
        histLayout = QtWidgets.QVBoxLayout()
        histLayout.addWidget(hist)
        histLayout.addLayout(boxLayout)
        histLayout.addWidget(self.histWidget.histToggle)
        self.histWidget.setLayout(histLayout)
        self.histLayout.insertWidget(0, self.histWidget)

        # Set initial splitter sizes, hide by default
        self.shapeSplitter.setSizes([1,0])
        self.analysisSplitter.setSizes([1,0])
        self.histSplitter.setSizes([0,1])

        # Context menu for showing panes
        self.showMenu = QtWidgets.QMenu('Show...')
        showShapes = QtWidgets.QAction('Shapes', self)
        showShapes.triggered.connect(lambda: self.shapeSplitter.setSizes([1000,1]))        
        self.showMenu.addAction(showShapes)
        showHist = QtWidgets.QAction('Histogram', self)
        showHist.triggered.connect(lambda: self.histSplitter.setSizes([1,1000]))
        self.showMenu.addAction(showHist)
        showAnalysis = QtWidgets.QAction('Analysis', self)
        showAnalysis.triggered.connect(lambda: self.analysisSplitter.setSizes([1000,1]))
        self.showMenu.addAction(showAnalysis)

        self.plotItems = []

        # Menu action for toggling fullscreen mode
        self.toggleFullscreenAction = QtWidgets.QAction('Fullscreen Mode', self)
        self.toggleFullscreenAction.setCheckable(True)
        self.toggleFullscreenAction.toggled.connect(self.toggleFullscreen)

        self.plotStyleMenu = QtWidgets.QMenu('1D Plot Style', self)
        self.plotStyleActionGroup = QtWidgets.QActionGroup(self)
        self.plotStyleActionGroup.setExclusive(True)
        self.linePlotAction = QtWidgets.QAction('Line', self.plotStyleActionGroup)
        self.linePlotAction.setCheckable(True)
        self.linePlotAction.setChecked(True)
        self.barPlotAction = QtWidgets.QAction('Bars', self.plotStyleActionGroup)
        self.barPlotAction.setCheckable(True)
        self.plotStyleMenu.addActions(
            [self.linePlotAction, self.barPlotAction])
        self.linePlotAction.triggered.connect(
            lambda checked: self.setCurrentPlotType('line'))
        self.barPlotAction.triggered.connect(
            lambda checked: self.setCurrentPlotType('bar'))
        self.currentDataItem = None

        self.imageColorMenu = QtWidgets.QMenu('Color Map', self)
        self.imageColorMapActions = {}
        self.imageColorMapActionGroup = QtWidgets.QActionGroup(self)
        self.imageColorMapActionGroup.setExclusive(True)
        gradient_editor = pyqtgraph.graphicsItems.GradientEditorItem
        color_map_names = sorted(gradient_editor.Gradients)
        for color_map_name in color_map_names:
            action = QtWidgets.QAction(
                color_map_name, self.imageColorMapActionGroup)
            action.setCheckable(True)
            action.triggered.connect(
                lambda checked, name=color_map_name:
                    self.setImageColorMap(name))
            self.imageColorMenu.addAction(action)
            self.imageColorMapActions[color_map_name] = action
        self.currentColorMap = (
            'grey' if 'grey' in self.imageColorMapActions
            else color_map_names[0])
        self.imageColorMapActions[self.currentColorMap].setChecked(True)

        self._menuStyle = None
        if sys.platform == 'darwin':
            self._menuStyle = QtWidgets.QStyleFactory.create('Fusion')
            if self._menuStyle is None:
                raise RuntimeError("Qt Fusion style is not available")
            self._menuStyle.setParent(self)

        # Guess that 2-d plot will be common
        # Need to initialise using plotMode = 2 or will not add PlotWidget
        # to layout
        self._plotMode = 2
        self.set2dPlot()
        self.plotMode = 2

        # defualt setting for locking viewBox to data
        self.panBounds = True

        # default setting for autoLevels of 2d plots
        self.autoLevels = True

    def mkQApp(self):
        return pyqtgraph.mkQApp()


 # Methods to setup plot areaD
 ##################################
    def set1dPlot(self):
        logging.debug("Set 1d Plot")
        self.deletePlotItems()
        self.plotView = pyqtgraph.PlotWidget()
        # self.plotObj = self.plotView.plotItem.plot()
        # self.plotItem = self.plotView.plotItem
        self.viewBox = self.plotView.getViewBox()
        self.viewBox.menu.addMenu(self.showMenu)
        self.viewBox.menu.addMenu(self.transformer.transMenu)
        self.viewBox.menu.addMenu(self.plotStyleMenu)
        self.viewBox.menu.addAction(self.toggleFullscreenAction)
        self.analysisPane.initRegion(self.plotView)
        self.analysisPane.regionCheckbox.setEnabled(True)
        self._configurePlotMenus()
        self.plotItems = []

    def set2dPlot(self):
        logging.debug("Set 2d Plot")
        self.deletePlotItems()
        self.plotView = pyqtgraph.PlotWidget()
        # self.plotItem = pyqtgraph.ImageItem()
        # self.plotView.addItem(self.plotItem)
        self.viewBox = self.plotView.getViewBox()
        # self.hist.setImageItem(self.plotItem)
        self.viewBox.menu.addMenu(self.showMenu)
        self.viewBox.menu.addMenu(self.transformer.transMenu)
        self.viewBox.menu.addMenu(self.imageColorMenu)
        self.viewBox.menu.addAction(self.toggleFullscreenAction)

        # lock aspect ratio to 1:1? Is there any reason not to?
        self.viewBox.setAspectLocked()

        self.analysisPane.regionCheckbox.setChecked(False)
        self.analysisPane.regionCheckbox.setEnabled(False)
        self._configurePlotMenus()
        self.plotItems = []

    def _configurePlotMenus(self):
        if self._menuStyle is None:
            return
        menus = [self.viewBox.menu, self.plotView.getPlotItem().ctrlMenu]
        while menus:
            menu = menus.pop()
            menu.setStyle(self._menuStyle)
            menus.extend(action.menu() for action in menu.actions()
                         if action.menu() is not None)

    @property
    def plotMode(self):
        return self._plotMode

    @plotMode.setter
    def plotMode(self, mode):
        if mode!=self.plotMode:
            if mode==1:
                self.set1dPlot()
            elif mode==2:
                self.set2dPlot()
            else:
                raise ValueError("Plot mode {} not available".format(mode))

        self._plotMode=mode
        self.plotLayout.addWidget(self.plotView)

        self.shapeDrawer.clearShapes()
        self.shapeDrawer.setView(self.plotView, self.plotItems)

    def deletePlotItems(self):
        for i in list(self.plotItems):
            self.deletePlotItem(i)
        for i in reversed(range(self.plotLayout.count())):
            self.plotLayout.itemAt(i).widget().setParent(None)
        self.currentDataItem = None

    def deletePlotItem(self, item):
        item.disconnectFromTransformer()
        if isinstance(item, MagicPlotDataItem) and item.barItem is not None:
            self.plotView.removeItem(item.barItem)
        self.plotItems.remove(item)
        self.plotView.removeItem(item)
        if not self.plotItems:
            self.data = None
            self.mousePosLabel.clear()
        if item is self.currentDataItem:
            self.currentDataItem = None

    @property
    def panBounds(self):
        return self._panBounds

    @panBounds.setter
    def panBounds(self, bounds):
        """
        Sets panBounds by autoRanging the viewBox then setting limits
        """
        try:
           self.viewBox.autoRange()
           if bounds is True:
               self._panBounds = True
               self.updatePanBounds()
           else:
               self._panBounds = False
               self.updatePanBounds()
        except AttributeError:
           pass

    def updatePanBounds(self, dataBounds=None, pad=100):
        if self._panBounds:
            try:
                x0 = self.viewBox.childrenBounds()[0][0]
                x1 = self.viewBox.childrenBounds()[0][1]
                y0 = self.viewBox.childrenBounds()[1][0]
                y1 = self.viewBox.childrenBounds()[1][1]
                self.viewBox.setLimits(xMin=x0  -pad,
                                        xMax=x1 + pad,
                                        yMin=y0 - pad,
                                        yMax=y1 + pad)
            except TypeError:
                pass
        else:
            self.viewBox.setLimits(xMin=None,
                                    xMax=None,
                                    yMin=None,
                                    yMax=None)

    def toggleFullscreen(self, check):
        if check:
            self.showFullScreen()
        else:
            self.showNormal()
        

# Mouse tracking on plot
##############################

    def mousePosMoved(self, pos):
        """
        method attached to pyqtgraph image widget which gets the mouse position
        If the mouse is in the image, print both the mouse position and
        pixel value to the gui
        """
        self.mousePos = self.viewBox.mapSceneToView(pos)
        value = None

        mousePos_x = self.mousePos.x()
        mousePos_y = self.mousePos.y()

        if self.data is not None:
            if self.plotMode == 1:
                try:
                    x_data, y_data = self.data
                    x_data = numpy.asarray(x_data)
                    y_data = numpy.asarray(y_data)
                    if x_data.size and y_data.size:
                        index = numpy.nanargmin(numpy.abs(x_data - mousePos_x))
                        value = y_data[index]
                except (TypeError, ValueError, IndexError):
                    value = None
            elif self.plotMode == 2:
                image = numpy.asarray(self.data)
                if image.ndim == 2:
                    column = int(numpy.floor(mousePos_x))
                    row = int(numpy.floor(mousePos_y))
                    if (0 <= column < image.shape[1]
                            and 0 <= row < image.shape[0]):
                        value = image[row, column]

        if value is not None:
            self.mousePosLabel.setText ("(%d,%d) : %.2f"%
                        (int(mousePos_x), int(mousePos_y), value) )
        else:
            self.mousePosLabel.clear()

    def setCurrentPlotType(self, plot_type):
        """Set the style of the most recently plotted 1D trace."""
        if self.currentDataItem is not None:
            self.currentDataItem.setType(plot_type)
            self.linePlotAction.setChecked(plot_type == 'line')
            self.barPlotAction.setChecked(plot_type == 'bar')

    def setImageColorMap(self, color_map_name):
        """Set the color map used by the image histogram and current image."""
        if color_map_name not in self.imageColorMapActions:
            raise ValueError("Unknown color map: {}".format(color_map_name))
        self.hist.gradient.loadPreset(color_map_name)
        self.currentColorMap = color_map_name
        self.imageColorMapActions[color_map_name].setChecked(True)


    # Plotting methods
    #####################################

    def getImageItem(self):
        """
        Returns an empty MagicPlotImageItem and adds it to magicplot window

        Returns:
            MagicPlotImageItem: an empty MagicPlotImageItem
        """
        if self.plotMode != 2:
            self.plotMode = 2
        for old_item in list(self.plotItems):
            self.deletePlotItem(old_item)
        imageItem = MagicPlotImageItem(self)
        self.plotItems.append(imageItem)
        self.plot2d(imageItem)
        return imageItem

    def getDataItem(self):
        """
        Returns an empty MagicPlotDataItem and adds it to magicplot window

        Returns:
            MagicPlotDataItem: an empty MagicPlotDataItem
        """
        dataItem = MagicPlotDataItem(self)
        if self.plotMode != 1:
            self.plotMode = 1
        self.plotItems.append(dataItem)
        self.plot1d(dataItem)
        return dataItem

    def plot(self, *args, **kwargs):
        """
        Plot data in the MagicPlot window.

        Accepts any dimension array as arguments, and will plot in either 1D or
        2D depending on shape. Accepts data in the following formats:

        ########DATA FORMATS#######

        Parameters:
            args:
            kwargs:

        Returns:
            MagicPlotDataItem: If 1D plot
            MagicPlotImageItem: If 2D plot
        """

        requested_mode = kwargs.pop('plotMode', None)
        if requested_mode not in (None, 1, 2):
            raise ValueError("plotMode must be 1, 2 or None")
        pan_bounds = kwargs.pop('panBounds', None)
        if not args:
            raise ValueError("plot requires data")

        data_array = numpy.asarray(args[0]) if len(args) == 1 else None
        is_image = (
            len(args) == 1
            and data_array is not None
            and data_array.ndim == 2
            and (requested_mode == 2
                 or (requested_mode is None and data_array.shape[1] != 2)))
        if requested_mode == 2 and not is_image:
            raise ValueError(
                "2D plotting requires one two-dimensional data array")

        if is_image:
            if self.plotMode != 2:
                self.plotMode = 2
            for old_item in list(self.plotItems):
                self.deletePlotItem(old_item)
            dataItem = MagicPlotImageItem(self, data_array, **kwargs)
            self.plotView.clear()
            self.plotItems.append(dataItem)
            self.plot2d(dataItem)
            self.data = dataItem.image
            self.dataUpdateSignal2d.emit(self.data)
        else:
            dataItem = MagicPlotDataItem(self, *args, **kwargs)
            if self.plotMode != 1 and not dataItem.overlay:
                self.plotMode = 1
            self.plotItems.append(dataItem)
            self.plot1d(dataItem)
            self.data = dataItem.getData()
            self.dataUpdateSignal1d.emit(self.data)

        if pan_bounds is not None:
            self.panBounds = pan_bounds

        if self._panBounds:
            self.updatePanBounds()

        return dataItem

    def _applyTransformedData(self, item, request_id, result, error):
        if item not in self.plotItems or item._transformRequestId != request_id:
            return
        if error:
            logging.error("Transform failed for %s:\n%s", item.name(), error)
            return
        item._setTransformedData(result)


    def plot1d(self, dataItem):
        """
        Add a MagicPlotDataItem to the 1D plot.

        Parameters:
            dataItem (MagicPlotDataItem): data item containing data to plot,
                returned by MagicPlot.plot() or MagicPlot.getDataItem()
        """
        self.plotView.addItem(dataItem)
        self.currentDataItem = dataItem
        self.linePlotAction.setChecked(dataItem.plotType == 'line')
        self.barPlotAction.setChecked(dataItem.plotType == 'bar')
        dataItem.updatePlotStyle()
        self.transformer.sigActiveToggle.connect(dataItem.transformToggle)
        dataItem.sigPlotChanged.connect(lambda:
            self.dataUpdateSignal1d.emit(dataItem.getData()))
        dataItem.sigPlotChanged.connect(dataItem.updateBarData)
        self.plotItems[-1].scene().sigMouseMoved.connect(
                self.mousePosMoved)
        self.shapeDrawer.setView(self.plotView, self.plotItems)
        self.updatePanBounds()
        self.viewBox.autoRange()

    def plot2d(self, imageItem):
        """
        Add a MagicPlotImageItem to the 2D plot.

        Only 1 ImageItem can be added at a time, so this overwrites whatever
        is already plotted.

        Parameters:
            imageItem (MagicPlotImageItem): image item containing data to plot,
                returned by MagicPlot.plot() or MagicPlot.getImageItem()
        """
        self.plotView.addItem(imageItem)
        self.transformer.sigActiveToggle.connect(imageItem.transformToggle)
        imageItem.sigImageChanged.connect(lambda:
            self.dataUpdateSignal2d.emit(imageItem.image))
        self.plotItem = imageItem
        self.initHist(imageItem)
        self.plotItem.scene().sigMouseMoved.connect(
                self.mousePosMoved)
        self.shapeDrawer.setView(self.plotView, self.plotItems)
        self.updatePanBounds()
        self.viewBox.autoRange()
        if imageItem.image is None or imageItem.image.size == 0:
            def fitFirstImage():
                if imageItem not in self.plotItems:
                    imageItem.sigImageChanged.disconnect(fitFirstImage)
                elif imageItem.image is not None and imageItem.image.size:
                    imageItem.sigImageChanged.disconnect(fitFirstImage)
                    self.viewBox.autoRange()

            imageItem.sigImageChanged.connect(fitFirstImage)

    def updatePlot(self):
        """
        Wrapper around QApplication.processEvents() so that live plotting works
        """
        QtGui.QApplication.instance().processEvents()


    def dataUpdateHandler(self, data):
        """
        Connected to the dataUpdate1d and dataUpdate2d signals, handles
        updating data in the plot.
        """
        self.data = data
        self.analysisPane.runPluginSignal.emit(data)
        if self.plotMode == 2 and self.autoLevels:
            self.setHistFromData(data)

    def plotRandom2d(self):
        data = 100*numpy.random.random((100,100))
        self.plot(data)

    def plotRandom1d(self):
        data = 100*numpy.random.random(100)
        self.plot(data)

##########Shape Drawing API######################

    def addRect(self, x, y, width, height, color='r'):
        """
        Add a rectangle to the plot.

        Parameters:
            x (float): x co-ordinate of lower-left corner
            y (float): y co-ordinate of lower-left corner
            width (float): width of rectangle
            height (float): height of rectangle
            color (Optional[str]): color of rectangle, see pyqtgraph.mkColor

        Returns:
            QGraphicsRectItem - the rectangle
        """
        qcolor = pyqtgraph.mkColor(color)
        rect = self.shapeDrawer.addRect(x, y, width, height, color=qcolor)
        return rect

    def addLine(self, x1, y1, x2, y2, color='r'):
        """
        Add a line to the plot.

        Parameters:
            x1 (float): x co-ordinate of beginning of line
            y1 (float): y co-ordinate of beginning of line
            x2 (float): x co-ordinate of end of line
            y2 (float): y co-ordinate of end of line
            color (Optional[str]): color of line, see pyqtgraph.mkColor

        Returns:
            QGraphicsLineItem - the line
        """
        qcolor = pyqtgraph.mkColor(color)
        line = self.shapeDrawer.addLine(x1, y1, x2, y2, color=qcolor)
        return line

    def addGrid(self, x, y, width, height, rows, columns, color='r'):
        """
        Add a grid to the plot.

        Parameters:
            x (float): x co-ordinate of lower-left corner
            y (float): y co-ordinate of lower-left corner
            width (float): width of grid
            height (float): height of grid
            rows (int): number of rows
            columns (int): number of columns
            color (Optional[str]): color of line, see pyqtgraph.mkColor

        Returns:
            Grid
        """
        qcolor = pyqtgraph.mkColor(color)
        grid = self.shapeDrawer.addGrid(x, y, width, height, rows, columns,
            color=qcolor)
        return grid

    def addCircle(self, x, y, r, color='r'):
        """
        Add a circle to the plot.

        Parameters:
            x (float): x co-ordinate of circle center
            y (float): y co-ordinate of circle center
            r (float): radius of circle
            color (Optional[str]): color of circle, see pyqtgraph.mkColor

        Returns:
            QGraphicsEllipseItem - the circle
        """
        qcolor = pyqtgraph.mkColor(color)
        circ = self.shapeDrawer.addCirc(x, y, r, color=qcolor)
        return circ

    def addElipse(self, x, y, rx, ry, color="r"):
        """
        Add an elipse to the plot.

        Parameters:
            x (float): x co-ordinate of elipse center
            y (float): y co-ordinate of elipse center
            rx (float): radius of elipse in x direction
            ry (float): radius of elipse in y direction
            color (Optional[str]): color of circle, see pyqtgraph.mkColor

        Returns:
            QGraphicsEllipseItem - the circle
        """
        qcolor = pyqtgraph.mkColor(color)
        elipse = self.shapeDrawer.addElipse(x, y, rx, ry, color=qcolor)
        return elipse

############ Histogram ###############

    def initHist(self, imageItem):
        """
        Initialise the histogram to control the levels of 2D plots.

        Parameters:
            imageItem (MagicPlotImageItem): the image item connected to
                the histogram
        """
        self.hist.setImageItem(imageItem)
        self.hist.sigLevelsChanged.connect(self.histWidget.histToggle.click)
        levels = imageItem.getLevels()
        try:
            self.hist.setLevels(levels[0], levels[1])
            self.histWidget.maxLevelBox.setValue(levels[1])
            self.histWidget.minLevelBox.setValue(levels[0])
            self.histWidget.histToggle.setChecked(True)
        except TypeError:
            logging.info('Empty ImageItem')

    def activateHistogram(self, checked):
        """
        Handles the "AutoLevels" checkbox below the histogram.

        When unchecked, the histogram will control the levels of the image,
        when checked image will use autoLevels=True

        Parameters:
            checked (bool): True if checkbox is checked, otherwise false
        """
        self.autoLevels = checked
        try:
            if not checked:
                self.hist.sigLevelsChanged.disconnect(
                    self.histWidget.histToggle.click)
                levels = self.plotItem.getLevels()
                self.plotItem.sigImageChanged.connect(self.setLevelsFromHist)
                self.hist.sigLevelsChanged.connect(self.setLevelBoxes)
                self.hist.setLevels(levels[0], levels[1])
            else:
                im = self.plotItem.image
                try:
                    self.plotItem.sigImageChanged.disconnect(self.setLevelsFromHist)
                except TypeError:
                    logging.debug('Histogram not connected so cannot disconnect')
                if im is not None:
                    self.plotItem.setLevels((im.min(), im.max()))
                    self.hist.setLevels(im.min(), im.max())
                self.hist.sigLevelsChanged.connect(
                    self.histWidget.histToggle.click)
        except TypeError:
            raise

    def setLevelBoxes(self):
        """
        Set the "Max" and "Min" boxes below the histogram to the levels
        that the histogram is set to.
        """
        levels = self.hist.getLevels()
        self.histWidget.maxLevelBox.setValue(levels[1])
        self.histWidget.minLevelBox.setValue(levels[0])

    def setHistFromBoxes(self):
        """
        Set the histogram levels from the "Max" and "Min" boxes
        """
        _max, _min = self.histWidget.maxLevelBox.value(), \
            self.histWidget.minLevelBox.value()
        self.hist.setLevels(_min, _max)

    def setLevelsFromHist(self):
        """
        Set the levels of the image from the histogram
        """
        levels = self.hist.getLevels()
        self.plotItem.setLevels(levels)

    def setHistFromData(self, data):
        """
        Set the levels of histogram from arbitrary data, fixes
        bug where updating data was not updating histogram

        Parameters:
            data (numpy.ndarray)
        """
        try:
            self.hist.blockSignals(True)
            _min, _max = data.min(), data.max()
            self.hist.setLevels(_min, _max)
            self.setLevelBoxes()
            self.hist.blockSignals(False)
        except AttributeError:
            # usually means trying to udpate hist with 1d data
            pass

class MagicPlotImageItem(pyqtgraph.ImageItem):
    """
    A class that defines 2D image data, wrapper around pyqtgraph.ImageItem()

    Returned by MagicPlot.plot()

    Use MagicPlot.getImageItem() to get an empty MagicPlotImageItem to use

    Parameters:
        parent (QObject): when plotting using MagicPlot.plot() or
            MagicPlot.getImageItem() this is set to the MagicPlot window
            so that transforms can be applied to the data

    Attributes:
        parent (QObject): the parent object of this ImageItem

        windows (list): List of pop-up MagicPlot windows generated
            by plotROI, used to update these plots and keep them in scope

        originalData (numpy.ndarray): When transforms are applied, the
            pre-transformed data is kept and replotted if the tranforms
            are turned off
    """
    def __init__(self, parent,  *args, **kwargs):
        self.parent = parent

        if 'name' in kwargs.keys():
            self._name = kwargs['name']
        else:
            self._name = '2DPlotItem'

        super(MagicPlotImageItem, self).__init__(*args, **kwargs)
        self._transformRequestId = 0
        self.windows = []
        self.sigImageChanged.connect(self.updateWindows)

    def disconnectFromTransformer(self):
        self._transformRequestId += 1
        self.parent.transformer.sigActiveToggle.disconnect(self.transformToggle)

    def setData(self, data, **kwargs):
        """
        Wrapper for pyqtgraph.ImageItem.setImage() to make it consistent with
        pyqtgraph.PlotDataItem.setData()
        """
        self.setImage(image=data, **kwargs)

    def setImage(self, image=None, **kwargs):
        """
        Extension of pyqtgraph.ImageItem.setImage() to allow transforms to be
        applied to the data before it is plotted.
        """
        # transform if transformer is active
        if self.parent.transformer.active and image is not None:
            self._transformRequestId += 1
            self.parent.transformer.transform(
                self, image, self._transformRequestId)
            return

        if not self.parent.autoLevels and 'levels' not in kwargs:
            kwargs.setdefault('autoLevels', False)

        # call the pyqtgraph.ImageItem.setImage() function
        super(MagicPlotImageItem, self).setImage(image, **kwargs)

    def _setTransformedData(self, data):
        super(MagicPlotImageItem, self).setImage(
            data, autoLevels=self.parent.autoLevels)

    def informViewBoundsChanged(self):
        super(MagicPlotImageItem, self).informViewBoundsChanged()
        if self.parent._panBounds:
            self.parent.updatePanBounds()

    def getData(self):
        """
        Wrapper around pyqtgraph.ImageItem.image to make it consistent with
        pyqtgraph.PlotDataItem.getData()
        """
        return self.image

    def plotROI(self, roi):
        """
        Plot the current region of interest in a new MagicPlot window.

        Parameters:
            roi (pyqtgraph.ROI): Region of Interest to use for plotting
        """
        window = MagicPlot()
        sliceData = roi.getArrayRegion(self.image, self)
        plt = window.plot(sliceData)
        window.show()
        self.windows.append([window, plt, roi])

    def freezeRoiWindows(self, roi):
        """Stop updating windows for a removed ROI, keeping their last data."""
        for entry in self.windows:
            if entry[2] is roi:
                entry[2] = None

    def updateWindows(self):
        """
        Update the RoI plots
        """
        for i in list(self.windows):
            try:
                window, plt, roi = i
                if roi is None:
                    continue
                if self.scene() is None or roi.scene() is not self.scene():
                    i[2] = None
                    continue
                sliceData = roi.getArrayRegion(self.image, self)
                plt.setData(sliceData)
            except (RuntimeError, ValueError, IndexError):
                logging.exception("Unable to update a region-of-interest plot")
                self.windows.remove(i)

    def transformToggle(self, checked):
        """
        Handles clicks on the 'Activate Transforms' menu option when this
        ImageItem is plotted. Stores the untransformed data.

        Parameters:
            checked (bool): If True, then transforms are applied and the
                original data is saved.
        """
        self._transformRequestId += 1
        if checked:
            self.originalData = self.getData()
            self.setData(self.getData())
        else:
            self.setData(self.originalData)
            self.originalData = None

    def updatePlot(self):
        """
        Wrapper around QApplication.processEvents() so that live plotting works
        """
        QtGui.QApplication.instance().processEvents()

    def name(self):
        """
        Added for parity with DataItem, which has a name method that can be 
        set using keyword argument 'name'
        """
        return self._name

class MagicPlotDataItem(pyqtgraph.PlotDataItem):
    """
    A class that defines a set of 1D plot data, wrapper around
    pyqtgraph.PlotDataItem()

    Returned by MagicPlot.plot()

    Use MagicPlot.getDataItem() to generate an empty MagicPlotDataItem
    to use

    Parameters:
        parent (QObject): when plotting using MagicPlot.plot() or
            MagicPlot.getDataItem() this is set to the MagicPlot window
            so that transforms can be applied to the data

    Attributes:
        parent (QObject): the parent object of this DataItem

        originalData (numpy.ndarray): When transforms are applied, the
        data = args[0]
        # transform if transformer is active
        if self.parent.transformer.active and data is not None:
            data = self.parent.transformer.transform(data)
            super(MagicPlotDataItem, self).setData(data, **kwargs)
            return
    """
    def __init__(self, parent, *args, **kwargs):
        # setData with pyqtgraph.PlotDataItem.setData()
        self.parent = parent
        super(MagicPlotDataItem, self).__init__(*args, **kwargs)
        self.plotType = 'line'
        self.barItem = None
        self._transformRequestId = 0

        # if item is to be plotted over a 2D plot
        if 'overlay' in kwargs.keys():
            self.overlay = kwargs['overlay']
        else:
            self.overlay = False
        
        # define PlotDataItem to handle transforming data
        self.transformItem = pyqtgraph.PlotDataItem()

        self.originalData = self.getData()

    def disconnectFromTransformer(self):
        self._transformRequestId += 1
        self.parent.transformer.sigActiveToggle.disconnect(self.transformToggle)

    def informViewBoundsChanged(self):
        super(MagicPlotDataItem, self).informViewBoundsChanged()
        if self.parent._panBounds:
            self.parent.updatePanBounds(dataBounds=[self.dataBounds(0), self.dataBounds(1)])

    def setColor(self, color):
        """
        Set the color of a line plot

        Parameters:
            color (str): The new color of the line,
                        ######POSSIBLE COLORS###########
        """
        self.setPen(pyqtgraph.mkPen(pyqtgraph.mkColor(color)))

    def setType(self, plotType):
        """
        Set the type of plot

        Parameters:
            plotType (str): A string describing the plot type, choose from
                'scatter', 'line' or 'bar'
        """

        if plotType not in ('scatter', 'line', 'bar'):
            raise ValueError("Plot type must be 'scatter', 'line' or 'bar'")

        self.plotType = plotType
        if plotType == 'bar':
            if self.barItem is None:
                self.barItem = pyqtgraph.BarGraphItem(
                    x=[], height=[], width=0.8, brush=self._barBrush())
            self.updatePlotStyle()
            return

        if self.barItem is not None:
            self.barItem.setVisible(False)
        self.setVisible(True)
        if plotType == 'scatter':
            self.setPen(None)
            self.setSymbol('o')
        else:
            self.setColor('w')
            self.setSymbol(None)

    def _barBrush(self):
        pen = self.opts.get('pen')
        if pen is None:
            try:
                color = pyqtgraph.intColor(self.parent.plotItems.index(self))
            except ValueError:
                color = pyqtgraph.intColor(0)
        elif hasattr(pen, 'color'):
            color = pen.color()
        else:
            color = pen
        return pyqtgraph.mkBrush(color)

    def _barWidths(self, x_data):
        unique_x = numpy.unique(x_data[numpy.isfinite(x_data)])
        if unique_x.size == 0:
            return numpy.ones(x_data.shape, dtype=float)

        gaps = numpy.diff(unique_x)
        positive_gaps = gaps[gaps > 0]
        fallback = numpy.median(positive_gaps) if positive_gaps.size else 1.0
        positions = numpy.searchsorted(unique_x, x_data)
        left = numpy.full(x_data.shape, numpy.nan, dtype=float)
        right = numpy.full(x_data.shape, numpy.nan, dtype=float)
        has_left = positions > 0
        has_right = positions < unique_x.size - 1
        left[has_left] = x_data[has_left] - unique_x[positions[has_left] - 1]
        right[has_right] = unique_x[positions[has_right] + 1] - x_data[has_right]
        distances = numpy.fmin(left, right)
        distances[~numpy.isfinite(distances)] = fallback
        return distances * 0.8

    def updatePlotStyle(self):
        if self.plotType == 'bar':
            if self.barItem is None:
                return
            if self.barItem.scene() is None and self.scene() is not None:
                self.parent.plotView.addItem(self.barItem)
            self.setVisible(False)
            self.barItem.setVisible(True)
            self.updateBarData()
        elif self.barItem is not None:
            self.barItem.setVisible(False)
            self.setVisible(True)

    def updateBarData(self, *args):
        if self.plotType != 'bar' or self.barItem is None:
            return
        data = self.getData()
        if (data is None or data[0] is None or data[1] is None):
            self.barItem.setOpts(x=[], height=[], width=0.8)
            return
        x_data = numpy.asarray(data[0], dtype=float)
        y_data = numpy.asarray(data[1], dtype=float)
        if x_data.shape != y_data.shape:
            raise ValueError("Bar plot x and y data must have matching shapes")
        finite = numpy.isfinite(x_data) & numpy.isfinite(y_data)
        x_data = x_data[finite]
        y_data = y_data[finite]
        self.barItem.setOpts(
            x=x_data,
            height=y_data,
            width=self._barWidths(x_data),
            brush=self._barBrush())

    def setData(self, *args, **kwargs):
        # transform if transformer is active
        if self.parent.transformer.active and not self.overlay:
            self.transformItem.setData(*args, **kwargs)
            self._transformRequestId += 1
            self.parent.transformer.transform(
                self, self.transformItem.getData(), self._transformRequestId)
            return

        super(MagicPlotDataItem, self).setData(*args, **kwargs)

    def _setTransformedData(self, data):
        super(MagicPlotDataItem, self).setData(data)

    def transformToggle(self, checked):
        """
        Handles clicks on the 'Activate Transforms' menu option when this
        DataItem is plotted. Stores the untransformed data.

        Parameters:
            checked (bool): If True, then transforms are applied and the
                original data is saved.
        """
        self._transformRequestId += 1
        if checked:
            self.originalData = self.getData()
            self.setData(self.getData()[0], self.getData()[1])
        else:
            self.setData(self.originalData[0], self.originalData[1])
            self.originalData = None

    def updatePlot(self):
        """
        Wrapper around QApplication.processEvents() so that live plotting works
        """
        QtGui.QApplication.instance().processEvents()

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication([])
    w = MagicPlot()
    w.plot(numpy.random.random((50,50)))
    w.show()
    # if (sys.flags.interactive != 1) or not hasattr(QtCore, 'PYQT_VERSION'):
    #     QtWidgets.QApplication.instance().exec_()

    try:
        __IPYTHON__
    except NameError:
        __IPYTHON__=False

    if (sys.flags.interactive != 1) or not hasattr(QtCore, 'PYQT_VERSION'):
        if not __IPYTHON__:
            QtWidgets.QApplication.instance().exec_()
