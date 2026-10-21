from __future__ import annotations
import sys
import threading
import psutil

class ResourceMonitor:
    """Sample process-tree resident memory; GPU peaks come from PyTorch's counter."""
    def __init__(self,interval=.05):
        self.interval=interval
        self.peak=0
        self.gpu_peak=0
        self._stop=threading.Event()
        self._thread=threading.Thread(target=self._sample,daemon=True)
    def _sample(self):
        process=psutil.Process()
        while not self._stop.is_set():
            try:
                resident=process.memory_info().rss
                for child in process.children(recursive=True):
                    try: resident+=child.memory_info().rss
                    except psutil.Error: continue
                self.peak=max(self.peak,resident)
            except psutil.Error: pass
            self._stop.wait(self.interval)
    def start(self):
        torch=sys.modules.get("torch")
        if torch is not None and torch.cuda.is_available(): torch.cuda.reset_peak_memory_stats()
        tensorflow=sys.modules.get("tensorflow")
        if tensorflow is not None:
            for device in tensorflow.config.list_physical_devices("GPU"):
                try: tensorflow.config.experimental.reset_memory_stats(device.name.replace("/physical_device:",""))
                except (ValueError,RuntimeError): pass
        self.peak=psutil.Process().memory_info().rss
        self._thread.start()
        return self
    def stop(self):
        self._stop.set();self._thread.join(timeout=1.)
        torch=sys.modules.get("torch")
        if torch is not None and torch.cuda.is_available(): self.gpu_peak=int(torch.cuda.max_memory_allocated())
        tensorflow=sys.modules.get("tensorflow")
        if tensorflow is not None:
            for device in tensorflow.config.list_physical_devices("GPU"):
                try:
                    information=tensorflow.config.experimental.get_memory_info(device.name.replace("/physical_device:",""))
                    self.gpu_peak=max(self.gpu_peak,information["peak"])
                except (ValueError,RuntimeError):
                    self.gpu_peak=None
                    break
        return dict(peak_memory=self.peak,peak_gpu_memory=self.gpu_peak,
                    memory_measurement="sampled process-tree RSS; torch/TF allocated GPU peak, null if unavailable")
