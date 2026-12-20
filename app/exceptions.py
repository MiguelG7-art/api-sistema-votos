"""Errores de negocio.

Los services lanzan estas excepciones sin saber nada de HTTP.
main.py las traduce a códigos HTTP (404 y 409) en un solo lugar.
"""


class NotFoundError(Exception):
    """El recurso pedido o referenciado no existe → 404."""


class ConflictError(Exception):
    """La petición es válida, pero choca con el estado actual de los datos → 409."""
