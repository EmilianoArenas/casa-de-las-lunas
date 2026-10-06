import logging

from app import config

_logger = logging.getLogger("asistente")
if not _logger.handlers:
    _manejador = logging.StreamHandler()
    _manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    _logger.addHandler(_manejador)
    _logger.setLevel(config.ASISTENTE_LOG_LEVEL)
    _logger.propagate = False


def log(etiqueta, mensaje, sensible=None):
    if sensible and config.ASISTENTE_LOG_SENSIBLE:
        mensaje = f"{mensaje} | {sensible}"
    _logger.info("[%s] %s", etiqueta, mensaje)


def error(etiqueta, mensaje):
    _logger.warning("[%s] %s", etiqueta, mensaje)
