"""A host hears what the core logs only through a sink it registers, so the core imports no host.

host_log.append(channel, text) passes one line to each registered sink; with none it goes to logging."""
import logging

_SINKS = []


def add_log_sink(sink):
    """A host registers a callable taking (channel, text); the same callable twice is kept once."""
    if sink not in _SINKS:
        _SINKS.append(sink)


class HostLog:
    """The one log object the core writes to, shaped like the log manager a host keeps."""

    def append(self, channel, text):
        """One line for a named channel -> each registered sink, else the logging module; never raises."""
        if not _SINKS:
            logging.getLogger("agentkern").info("[%s] %s", channel, str(text).rstrip())
            return
        for sink in list(_SINKS):
            try:
                sink(channel, text)
            except Exception:
                logging.getLogger("agentkern").exception("a log sink failed")


host_log = HostLog()
