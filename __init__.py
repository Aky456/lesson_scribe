# -*- coding: utf-8 -*-
"""QGIS plugin entry point.

QGIS imports this package and calls ``classFactory`` with the ``iface``
object. Keeping the import of the plugin module *inside* the function means a
syntax error in plugin.py will not break the whole QGIS start-up sequence.
"""

PLUGIN_VERSION = "1.0.3"


def classFactory(iface):  # noqa: N802  (QGIS requires this exact name)
    from .plugin import LessonScribePlugin

    return LessonScribePlugin(iface)


def name():
    return "LessonScribe"


def description():
    return "Record your QGIS workflow and turn it into a readable lesson handout"


def version():
    return PLUGIN_VERSION


def icon():
    import os

    return os.path.join(os.path.dirname(__file__), "icon.png")


def authorName():
    return "Zhou Yuqi"
