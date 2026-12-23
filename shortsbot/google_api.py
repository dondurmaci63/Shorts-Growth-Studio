"""Google API clients (YouTube, Analytics, Drive)."""

from __future__ import annotations


def _accept_empty_answers() -> None:
    """httplib2 0.32 stops with "range() arg 3 must not be zero" on an answer that is marked as compressed but
    has no content. YouTube answers some finished jobs like that (e.g. the watermark), so they looked failed."""
    import httplib2
    original = getattr(httplib2, "_decompressContent", None)
    if original is None or getattr(original, "accepts_empty", False):
        return

    def decompress(response, content, *args, **kw):
        return original(response, content, *args, **kw) if content else content

    decompress.accepts_empty = True
    httplib2._decompressContent = decompress


def build(name: str, version: str, creds):
    from googleapiclient.discovery import build as google_build
    _accept_empty_answers()
    return google_build(name, version, credentials=creds, cache_discovery=False)
