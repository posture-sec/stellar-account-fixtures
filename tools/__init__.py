"""Tools that write and read the fixture corpus.

``capture.py`` writes a captured fixture and its root document; ``manifest.py`` prints one
JSON line per fixture so a consumer can pin the corpus by content. The two modules are a
package so mypy and importers agree on one name for them (``tools.capture`` and
``tools.manifest``) instead of the bare top-level ``capture`` that the ``tools/`` directory
on ``sys.path`` used to make possible.
"""
