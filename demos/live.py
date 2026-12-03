"""Simple live-updating 2D image example using MagicPlot."""

import magicplot
import numpy
import threading

from PyQt5 import QtCore

class DummyCCD():

    def __init__(self, size_x, size_y):
        self.size_x = size_x
        self.size_y = size_y
        self.data = numpy.random.normal(0,1,size=(10, self.size_x, self.size_y))
        self.i = 0

    def grab_frame(self):
        self.i += 1
        return self.data[self.i%10]

class UpdateThread(QtCore.QThread):
    """
    QThread to update plot. Taken from AOplot.
    """
    # Create signals:
    # (a) for updating the plot when new data arrives:
    updateSignal       = QtCore.pyqtSignal(object)

    def __init__(self, decimation):
        super(UpdateThread, self).__init__()
        if decimation <= 0:
            raise ValueError('decimation must be greater than zero')
        self.decimation = decimation
        self.ccd = DummyCCD(100,100)
        self._stopEvent = threading.Event()

    # This function is called when you say "updateThread.start()":
    def run(self):
        while not self._stopEvent.is_set():
            frame = self.ccd.grab_frame()
            self.emitUpdateSignal(frame)
            if self._stopEvent.wait(1.0 / self.decimation):
                break

    def stop(self):
        self._stopEvent.set()

    # This function is called by the RTC everytime new data is ready:
    def emitUpdateSignal(self, data ):
        """
        Emit the signal saying that new data is ready, and pass the data to the
        slot that is connected to this signal.

        Args:
            data : ["data", streamname, (data, frame time, frame number)]
                   this is the structure of a data package coming from darc

        Returns:
            nothing
        """
        self.updateSignal.emit( data)


def main():
    app = magicplot.pyqtgraph.mkQApp()
    plt = magicplot.MagicPlot()
    image = plt.getImageItem()
    plt.show()
    thread = UpdateThread(10)
    thread.updateSignal.connect(image.setData)
    thread.start()
    try:
        app.exec_()
    finally:
        thread.stop()
        thread.wait()
        plt.close()


if __name__ == '__main__':
    main()


