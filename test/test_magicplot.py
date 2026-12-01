import numpy
import pytest
import importlib
from types import SimpleNamespace
from unittest.mock import Mock

import magicplot
from PyQt5 import QtTest
from magicplot.analysisPane import Region
from magicplot.shapeHolder import ShapeContainer


@pytest.fixture(scope='session')
def qapp():
    return magicplot.pyqtgraph.mkQApp()


@pytest.fixture
def plot_widget(qapp):
    widget = magicplot.MagicPlot()
    yield widget
    widget.close()


def test_context_menu_switches_latest_trace_to_live_bars(plot_widget):
    first_item = plot_widget.plot(numpy.array([1.0, 2.0, 3.0]))
    item = plot_widget.plot(numpy.array([4.0, 5.0, 6.0]))

    plot_widget.barPlotAction.trigger()

    assert first_item.plotType == 'line'
    assert item.plotType == 'bar'
    assert not item.isVisible()
    assert item.barItem.isVisible()
    numpy.testing.assert_array_equal(item.barItem.opts['x'], [0, 1, 2])
    numpy.testing.assert_allclose(item.barItem.opts['width'], [0.8, 0.8, 0.8])

    item.setData([1.0, 3.0, 7.0], [10.0, 20.0, 30.0])
    numpy.testing.assert_array_equal(item.barItem.opts['x'], [1.0, 3.0, 7.0])
    numpy.testing.assert_array_equal(item.barItem.opts['height'], [10, 20, 30])
    numpy.testing.assert_allclose(item.barItem.opts['width'], [1.6, 1.6, 3.2])

    plot_widget.linePlotAction.trigger()
    assert item.plotType == 'line'
    assert item.isVisible()
    assert not item.barItem.isVisible()


def test_replotting_cleans_all_traces_and_their_bar_items(plot_widget):
    first = plot_widget.plot(numpy.array([1.0, 2.0]))
    second = plot_widget.plot(numpy.array([3.0, 4.0]))
    second.setType('bar')
    old_bar = second.barItem

    image = plot_widget.plot(numpy.arange(6).reshape(2, 3))

    assert plot_widget.plotItems == [image]
    assert first.scene() is None
    assert second.scene() is None
    assert old_bar.scene() is None


def test_get_image_item_replaces_existing_image(plot_widget):
    first = plot_widget.getImageItem()
    first.setData(numpy.arange(6).reshape(2, 3))

    second = plot_widget.getImageItem()

    assert plot_widget.plotItems == [second]
    assert first.scene() is None


@pytest.mark.parametrize('transformed', [False, True])
@pytest.mark.parametrize('show_before_frame', [False, True])
def test_first_live_image_fits_view_without_resetting_later_updates(
        plot_widget, qapp, transformed, show_before_frame):
    if show_before_frame:
        plot_widget.show()
    item = plot_widget.getImageItem()
    qapp.processEvents()
    data = numpy.arange(6000.0).reshape(60, 100)

    if transformed:
        item._setTransformedData(data)
    else:
        item.setData(data)
    if not show_before_frame:
        plot_widget.show()
    qapp.processEvents()

    bounds = plot_widget.viewBox.mapFromItemToView(
        item, item.boundingRect()).boundingRect()
    x_range, y_range = plot_widget.viewBox.viewRange()
    assert x_range[0] <= bounds.left() and x_range[1] >= bounds.right()
    assert y_range[0] <= bounds.top() and y_range[1] >= bounds.bottom()

    plot_widget.viewBox.setRange(
        xRange=(10, 20), yRange=(10, 20), padding=0)
    QtTest.QTest.qWait(100)
    zoomed_range = plot_widget.viewBox.viewRange()
    item.setData(data + 1)
    qapp.processEvents()
    numpy.testing.assert_allclose(plot_widget.viewBox.viewRange(), zoomed_range)


def test_context_menu_color_map_updates_image(plot_widget):
    plot_widget.plot(numpy.arange(12).reshape(3, 4))
    plot_widget.setImageColorMap('viridis')
    viridis_lut = plot_widget.hist.getLookupTable(n=256)

    plot_widget.imageColorMapActions['grey'].trigger()

    assert plot_widget.currentColorMap == 'grey'
    assert plot_widget.imageColorMapActions['grey'].isChecked()
    grayscale_lut = plot_widget.hist.getLookupTable(n=256)
    assert not numpy.array_equal(grayscale_lut, viridis_lut)


@pytest.mark.parametrize('selection', ['boxes', 'histogram'])
@pytest.mark.parametrize('transformed', [False, True])
def test_manual_histogram_levels_survive_new_frames(
        plot_widget, qapp, selection, transformed):
    item = plot_widget.getImageItem()
    item.setData(numpy.arange(16.0).reshape(4, 4))

    if selection == 'boxes':
        plot_widget.histWidget.minLevelBox.setValue(2)
        plot_widget.histWidget.maxLevelBox.setValue(8)
    else:
        plot_widget.hist.setLevels(2, 8)

    assert not plot_widget.histWidget.histToggle.isChecked()
    frame = numpy.arange(16.0).reshape(4, 4) + 100
    if transformed:
        item._setTransformedData(frame)
    else:
        item.setData(frame)
    qapp.processEvents()

    numpy.testing.assert_allclose(plot_widget.hist.getLevels(), (2, 8))
    numpy.testing.assert_allclose(item.getLevels(), (2, 8))
    assert plot_widget.histWidget.minLevelBox.value() == 2
    assert plot_widget.histWidget.maxLevelBox.value() == 8

    plot_widget.histWidget.histToggle.setChecked(True)
    item.setData(frame + 100)
    qapp.processEvents()
    numpy.testing.assert_allclose(plot_widget.hist.getLevels(), (200, 215))
    numpy.testing.assert_allclose(item.getLevels(), (200, 215))

    plot_widget.hist.setLevels(203, 210)
    item.setData(frame + 200)
    qapp.processEvents()
    numpy.testing.assert_allclose(plot_widget.hist.getLevels(), (203, 210))
    numpy.testing.assert_allclose(item.getLevels(), (203, 210))


def test_auto_histogram_can_be_reenabled_before_first_frame(plot_widget):
    item = plot_widget.getImageItem()
    plot_widget.histWidget.histToggle.setChecked(False)
    plot_widget.histWidget.histToggle.setChecked(True)

    item.setData(numpy.arange(16.0).reshape(4, 4))

    numpy.testing.assert_allclose(item.getLevels(), (0, 15))


def test_manual_histogram_levels_set_before_first_frame_are_preserved(plot_widget):
    item = plot_widget.getImageItem()
    plot_widget.hist.setLevels(2, 8)

    item.setData(numpy.arange(16.0).reshape(4, 4))

    assert not plot_widget.histWidget.histToggle.isChecked()
    numpy.testing.assert_allclose(plot_widget.hist.getLevels(), (2, 8))
    numpy.testing.assert_allclose(item.getLevels(), (2, 8))


def test_macos_context_menus_use_fusion_without_changing_app_style(
        qapp, monkeypatch):
    module = importlib.import_module('magicplot.magicplot')
    monkeypatch.setattr(module, 'sys', SimpleNamespace(platform='darwin'))
    app_style = qapp.style()
    widget = magicplot.MagicPlot()
    try:
        for mode in (2, 1, 2):
            widget.plotMode = mode
            menus = [widget.viewBox.menu, widget.plotView.getPlotItem().ctrlMenu]
            while menus:
                menu = menus.pop()
                assert menu.style().objectName().lower() == 'fusion'
                menus.extend(action.menu() for action in menu.actions()
                             if action.menu() is not None)
            assert qapp.style() is app_style
    finally:
        widget.close()


def test_image_mouse_readout_includes_first_row_and_column(plot_widget):
    image = numpy.arange(12).reshape(3, 4)
    plot_widget.plot(image)
    plot_widget.viewBox.mapSceneToView = (
        lambda pos: magicplot.QtCore.QPointF(0.0, 1.0))

    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())

    assert '4.00' in plot_widget.mousePosLabel.text()


def test_live_image_mouse_readout_updates_and_clears(plot_widget):
    item = plot_widget.getImageItem()
    plot_widget.viewBox.mapSceneToView = (
        lambda pos: magicplot.QtCore.QPointF(0.0, 0.0))

    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert plot_widget.mousePosLabel.text() == ''

    item.setData(numpy.array([[1.0, 2.0], [3.0, 4.0]]))
    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert '1.00' in plot_widget.mousePosLabel.text()

    item.setData(numpy.array([[9.0, 2.0], [3.0, 4.0]]))
    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert '9.00' in plot_widget.mousePosLabel.text()

    plot_widget.getImageItem()
    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert plot_widget.mousePosLabel.text() == ''


def test_line_mouse_readout_uses_actual_x_coordinates(plot_widget):
    plot_widget.plot(numpy.array([-2.0, 0.5, 5.0]), numpy.array([10, 20, 30]))
    plot_widget.viewBox.mapSceneToView = (
        lambda pos: magicplot.QtCore.QPointF(0.4, 0.0))

    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())

    assert '20.00' in plot_widget.mousePosLabel.text()


def test_live_line_mouse_readout_uses_updated_data(plot_widget):
    item = plot_widget.getDataItem()
    plot_widget.viewBox.mapSceneToView = (
        lambda pos: magicplot.QtCore.QPointF(0.4, 0.0))

    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert plot_widget.mousePosLabel.text() == ''

    item.setData([0.0, 1.0], [7.0, 8.0])
    plot_widget.mousePosMoved(magicplot.QtCore.QPointF())
    assert '7.00' in plot_widget.mousePosLabel.text()


def test_region_selects_samples_by_x_coordinate():
    region = Region()
    region.setRegion((20, 60))

    x_data = numpy.array([10, 20, 40, 100])
    y_data = numpy.array([1, 2, 3, 4])
    selected_x, selected_y = region.setData((x_data, y_data))

    numpy.testing.assert_array_equal(selected_x, [20, 40])
    numpy.testing.assert_array_equal(selected_y, [2, 3])


def test_shape_model_adds_and_removes_rows():
    model = ShapeContainer(None)
    shape = magicplot.QtWidgets.QGraphicsRectItem()

    model.append(shape)
    assert model.rowCount(magicplot.QtCore.QModelIndex()) == 1

    model.removeShape(model.index(0))
    assert model.rowCount(magicplot.QtCore.QModelIndex()) == 0


def test_grid_requires_positive_dimensions():
    with pytest.raises(ValueError):
        magicplot.grid.Grid(magicplot.QtCore.QRectF(0, 0, 1, 1), 0, 2)


def test_two_row_images_are_not_mistaken_for_one_dimensional_transform_data(
        plot_widget):
    plugins = plot_widget.transformer.dialog.plugin_dict
    image = numpy.arange(6.0).reshape(2, 3) + 1

    plugins['add'].setData(image)
    numpy.testing.assert_array_equal(
        plugins['add'].transform(), image + 1)

    plugins['Log'].setData(image)
    numpy.testing.assert_allclose(
        plugins['Log'].transform(), numpy.log(image))

    plugins['2d Fourier Transform'].setData((image[0], image[1]))
    with pytest.raises(ValueError, match='2D'):
        plugins['2d Fourier Transform'].transform()


def test_transform_results_are_applied_only_to_the_requesting_trace(
        plot_widget, qapp):
    first = plot_widget.plot(numpy.array([1.0, 2.0]))
    second = plot_widget.plot(numpy.array([10.0, 20.0]))
    plot_widget.transformer.dialog.aList.addItem('add')
    plot_widget.transformer.active = True

    first.setData([0.0, 1.0], [1.0, 2.0])
    second.setData([0.0, 1.0], [10.0, 20.0])
    assert magicplot.QtCore.QThreadPool.globalInstance().waitForDone(5000)
    qapp.processEvents()

    numpy.testing.assert_array_equal(first.getData()[1], [2.0, 3.0])
    numpy.testing.assert_array_equal(second.getData()[1], [11.0, 21.0])


def test_disabling_transforms_ignores_late_results(plot_widget):
    item = plot_widget.plot(numpy.array([1.0, 2.0]))
    request_id = item._transformRequestId

    item.transformToggle(False)
    plot_widget._applyTransformedData(
        item, request_id, numpy.array([100.0, 200.0]), None)

    numpy.testing.assert_array_equal(item.getData()[1], [1.0, 2.0])


def test_two_column_image_can_be_selected_explicitly(plot_widget):
    image = numpy.arange(8).reshape(4, 2)

    item = plot_widget.plot(image, plotMode=2)

    assert item.image.shape == (4, 2)


def test_analysis_plugins_receive_expected_1d_values(plot_widget):
    plugins = {plugin.name: plugin
               for plugin in plot_widget.analysisPane.pluginList}
    x_data = numpy.array([10.0, 20.0])
    y_data = numpy.array([2.0, 4.0])
    plugins['Average'].setData((x_data, y_data))
    plugins['Code'].setData((x_data, y_data))
    plugins['Code'].params['code'] = 'output = numpy.mean(data[1])'

    assert plugins['Average'].run() == 3.0
    assert plugins['Code'].run() == 3.0


@pytest.mark.parametrize('data, expected', [
    ((numpy.array([10.0, 20.0]), numpy.array([2.0, 4.0])), 3.0),
    (numpy.array([[1.0, 2.0], [3.0, 6.0]]), 3.0),
])
def test_code_analysis_starter_example(plot_widget, data, expected):
    plugin = next(plugin for plugin in plot_widget.analysisPane.pluginList
                  if plugin.name == 'Code')
    plugin.setData(data)
    plugin.setParams()

    assert plugin.run() == expected


def test_code_analysis_starter_example_runs_on_plot_update(plot_widget, qapp):
    pane = plot_widget.analysisPane
    plugin = next(plugin for plugin in pane.pluginList
                  if plugin.name == 'Code')
    pane.activeCheckbox.setChecked(True)

    plot_widget.plot(numpy.array([2.0, 4.0]))
    assert magicplot.QtCore.QThreadPool.globalInstance().waitForDone(5000)
    qapp.processEvents()

    assert float(plugin.outputBox.toPlainText()) == 3.0


def test_transform_parameter_widget_uses_pyqt5_widgets(plot_widget):
    plugin = plot_widget.transformer.dialog.plugin_dict['add']

    plugin.generateUi()

    assert isinstance(
        plugin.paramBoxList['add'], magicplot.QtWidgets.QDoubleSpinBox)


def test_shape_dialog_can_open_before_any_plot(plot_widget):
    from magicplot.shapeDrawer import RectDialog

    dialog = RectDialog(parent=plot_widget.shapeDrawer)

    assert not dialog.roiButton.isEnabled()
    dialog.close()


def test_entered_rectangle_uses_dialog_color(plot_widget):
    from magicplot.shapeDrawer import RectDialog

    plot_widget.plot([1.0, 2.0])
    drawer = plot_widget.shapeDrawer
    drawer.dialog = RectDialog(parent=drawer)
    drawer.dialog.color = magicplot.QtGui.QColor('blue')

    drawer.drawRectFromValues()

    assert drawer.shapes[-1].pen().color() == magicplot.QtGui.QColor('blue')


def test_cancelling_shape_drawing_removes_preview_and_disconnects(
        plot_widget):
    plot_widget.plot([1.0, 2.0])
    drawer = plot_widget.shapeDrawer
    called = Mock()
    drawer._connectDrawing(drawer.scene.sigMouseMoved, called)
    shape = magicplot.QtWidgets.QGraphicsRectItem()
    drawer.shapes.append(shape)
    drawer.plotView.addItem(shape)
    drawer._drawingShape = shape

    drawer._cancelDrawing()
    drawer.scene.sigMouseMoved.emit(magicplot.QtCore.QPointF())

    assert shape not in drawer.shapes.shapeList
    called.assert_not_called()


def test_roi_updates_are_not_connected_multiple_times(plot_widget):
    plot_widget.plot(numpy.arange(16).reshape(4, 4))
    drawer = plot_widget.shapeDrawer
    shape = magicplot.QtWidgets.QGraphicsRectItem(
        magicplot.QtCore.QRectF(0, 0, 2, 2))
    drawer.dialog = SimpleNamespace(
        shape=shape, getValues=lambda: (0, 0, 2, 2))
    update_windows = Mock()
    drawer.plotItems[0].updateWindows = update_windows

    drawer.setROI(True)
    drawer.setROI(True)
    update_windows.reset_mock()
    drawer.roi.sigRegionChanged.emit(drawer.roi)

    update_windows.assert_called_once()
    drawer.removeRoi()


def test_removing_roi_freezes_all_associated_windows(plot_widget):
    image = plot_widget.plot(numpy.arange(64.0).reshape(8, 8))
    drawer = plot_widget.shapeDrawer
    shape = magicplot.QtWidgets.QGraphicsRectItem(
        magicplot.QtCore.QRectF(0, 0, 4, 4))
    drawer.dialog = SimpleNamespace(
        shape=shape, getValues=lambda: (0, 0, 4, 4))
    drawer.setROI(True)
    image.plotROI(drawer.roi)
    image.plotROI(drawer.roi)
    windows = list(image.windows)
    try:
        initial_images = [plot.image.copy() for _, plot, _ in windows]
        image.setData(numpy.arange(64.0).reshape(8, 8) + 10)
        frozen_images = [plot.image.copy() for _, plot, _ in windows]
        for initial, updated in zip(initial_images, frozen_images):
            numpy.testing.assert_allclose(updated, initial + 10)
        drawer.removeRoi()
        image.updateWindows()
        image.setData(numpy.arange(64.0).reshape(8, 8) + 20)

        assert len(image.windows) == 2
        for (_, plot, roi), frozen in zip(image.windows, frozen_images):
            assert roi is None
            numpy.testing.assert_array_equal(plot.image, frozen)
    finally:
        for window, _, _ in windows:
            window.close()


def test_detached_roi_does_not_stop_other_roi_windows(plot_widget):
    image = plot_widget.plot(numpy.arange(64.0).reshape(8, 8))
    first = magicplot.pyqtgraph.RectROI((0, 0), (4, 4))
    second = magicplot.pyqtgraph.RectROI((2, 2), (4, 4))
    plot_widget.plotView.addItem(first)
    plot_widget.plotView.addItem(second)
    image.plotROI(first)
    image.plotROI(second)
    windows = list(image.windows)
    try:
        first_before = windows[0][1].image.copy()
        second_before = windows[1][1].image.copy()
        plot_widget.plotView.removeItem(first)

        image.setData(numpy.arange(64.0).reshape(8, 8) + 10)

        assert image.windows[0][2] is None
        assert image.windows[1][2] is second
        numpy.testing.assert_array_equal(windows[0][1].image, first_before)
        numpy.testing.assert_allclose(windows[1][1].image, second_before + 10)
    finally:
        for window, _, _ in windows:
            window.close()
