"""Simple live-updating 1D line-plot example using MagicPlot."""

import threading

import magicplot
import numpy
from PyQt5 import QtCore


class LiveTraceThread(QtCore.QThread):
    updateSignal = QtCore.pyqtSignal(object, object)

    def __init__(self, x_data, updates_per_second=10):
        super(LiveTraceThread, self).__init__()
        if not numpy.isfinite(updates_per_second) or updates_per_second <= 0:
            raise ValueError('updates_per_second must be finite and positive')
        self.x_data = numpy.asarray(x_data)
        if self.x_data.ndim != 1 or self.x_data.size < 2:
            raise ValueError('x_data must contain at least two 1D samples')
        self.updates_per_second = updates_per_second
        self._stopEvent = threading.Event()

    def run(self):
        phase = 0.0
        while not self._stopEvent.is_set():
            y_data = numpy.sin(self.x_data + phase)
            self.updateSignal.emit(self.x_data, y_data)
            phase += 0.1
            if self._stopEvent.wait(1.0 / self.updates_per_second):
                break

    def stop(self):
        self._stopEvent.set()


def main():
    app = magicplot.pyqtgraph.mkQApp()
    x_data = numpy.linspace(0, 4 * numpy.pi, 500)
    plot = magicplot.MagicPlot()
    trace = plot.plot(x_data, numpy.sin(x_data))
    plot.show()

    thread = LiveTraceThread(x_data)
    thread.updateSignal.connect(trace.setData)
    thread.start()
    try:
        app.exec_()
    finally:
        thread.stop()
        thread.wait()
        plot.close()


if __name__ == '__main__':
    main()
