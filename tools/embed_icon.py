"""Embed the desktop waveform as a Windows icon group after go build."""
import struct
import sys
from io import BytesIO

import pywin32_bootstrap
import win32api
import wx


def waveform(size):
    # Draw at 4x resolution to keep the small taskbar sizes legible.
    scale = size * 4 / 32
    bitmap = wx.Bitmap(size * 4, size * 4)
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush("#344966"))
    dc.Clear()
    dc.SetPen(wx.Pen("white", round(3 * scale)))
    dc.DrawLines([(round(x * scale), round(y * scale))
                  for x, y in [(4, 21), (11, 21), (11, 10), (21, 10), (21, 21), (28, 21)]])
    dc.SelectObject(wx.NullBitmap)
    image = bitmap.ConvertToImage().Scale(size, size, wx.IMAGE_QUALITY_HIGH)
    stream = BytesIO()
    if not image.SaveFile(stream, wx.BITMAP_TYPE_PNG):
        raise RuntimeError("Could not encode icon")
    return stream.getvalue()


def embed(path):
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    group = struct.pack("<HHH", 0, 1, len(sizes))
    handle = win32api.BeginUpdateResource(path, False)
    try:
        for index, size in enumerate(sizes, 1):
            data = waveform(size)
            win32api.UpdateResource(handle, 3, index, data, 0)  # RT_ICON
            side = size % 256
            group += struct.pack("<BBBBHHIH", side, side, 0, 0, 1, 32, len(data), index)
        win32api.UpdateResource(handle, 14, 1, group, 0)  # RT_GROUP_ICON
    except BaseException:
        win32api.EndUpdateResource(handle, True)
        raise
    win32api.EndUpdateResource(handle, False)


if __name__ == "__main__":
    app = wx.App(False)
    embed(sys.argv[1])
