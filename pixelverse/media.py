"""Reads and controls the Spotify desktop app through Windows media controls."""
import asyncio

try:
    from winrt.windows.media.control import \
        GlobalSystemMediaTransportControlsSessionManager as Manager
except ImportError:
    Manager = None


async def _spotify():
    manager = await Manager.request_async()
    return next((s for s in manager.get_sessions()
                 if "spotify" in s.source_app_user_model_id.lower()), None)


async def _run(action):
    session = await _spotify()
    if session is None:
        return ("Open Spotify and play a song", "", 0)
    if action:
        await getattr(session, action)()
    info = await session.try_get_media_properties_async()
    seconds = int(session.get_timeline_properties().position.total_seconds())
    return (info.title, info.artist, seconds)


def spotify(action=None):
    if Manager is None:
        return ("Windows media support is not installed", "", 0)
    try:
        return asyncio.run(_run(action))
    except OSError as error:
        return (f"Could not read Spotify: {error}", "", 0)
