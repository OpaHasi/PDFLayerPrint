from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass

from PIL import Image


if ctypes.sizeof(ctypes.c_void_p) == 8:
    ULONG_PTR = ctypes.c_ulonglong
else:
    ULONG_PTR = ctypes.c_ulong


class DOCINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_int),
        ("lpszDocName", wintypes.LPCWSTR),
        ("lpszOutput", wintypes.LPCWSTR),
        ("lpszDatatype", wintypes.LPCWSTR),
        ("fwType", wintypes.DWORD),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class RGBQUAD(ctypes.Structure):
    _fields_ = [
        ("rgbBlue", ctypes.c_byte),
        ("rgbGreen", ctypes.c_byte),
        ("rgbRed", ctypes.c_byte),
        ("rgbReserved", ctypes.c_byte),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]


@dataclass(frozen=True)
class PrinterPage:
    printable_width: int
    printable_height: int
    offset_x: int
    offset_y: int
    dpi_x: int
    dpi_y: int


winspool = ctypes.WinDLL("winspool.drv", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

winspool.GetDefaultPrinterW.argtypes = [wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
winspool.GetDefaultPrinterW.restype = wintypes.BOOL
winspool.EnumPrintersW.argtypes = [
    wintypes.DWORD,
    wintypes.LPWSTR,
    wintypes.DWORD,
    wintypes.LPBYTE,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
]
winspool.EnumPrintersW.restype = wintypes.BOOL

gdi32.CreateDCW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPVOID]
gdi32.CreateDCW.restype = wintypes.HDC
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.DeleteDC.restype = wintypes.BOOL
gdi32.StartDocW.argtypes = [wintypes.HDC, ctypes.POINTER(DOCINFOW)]
gdi32.StartDocW.restype = ctypes.c_int
gdi32.EndDoc.argtypes = [wintypes.HDC]
gdi32.EndDoc.restype = ctypes.c_int
gdi32.AbortDoc.argtypes = [wintypes.HDC]
gdi32.AbortDoc.restype = ctypes.c_int
gdi32.StartPage.argtypes = [wintypes.HDC]
gdi32.StartPage.restype = ctypes.c_int
gdi32.EndPage.argtypes = [wintypes.HDC]
gdi32.EndPage.restype = ctypes.c_int
gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.GetDeviceCaps.restype = ctypes.c_int
gdi32.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.SetStretchBltMode.restype = ctypes.c_int
gdi32.StretchDIBits.argtypes = [
    wintypes.HDC,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.POINTER(BITMAPINFO),
    ctypes.c_uint,
    wintypes.DWORD,
]
gdi32.StretchDIBits.restype = ctypes.c_int


PRINTER_ENUM_LOCAL = 0x00000002
PRINTER_ENUM_CONNECTIONS = 0x00000004
HORZRES = 8
VERTRES = 10
LOGPIXELSX = 88
LOGPIXELSY = 90
PHYSICALOFFSETX = 112
PHYSICALOFFSETY = 113
BI_RGB = 0
DIB_RGB_COLORS = 0
SRCCOPY = 0x00CC0020
HALFTONE = 4


def _raise_last_error(message: str) -> None:
    error = ctypes.get_last_error()
    raise OSError(error, f"{message}: Windows error {error}")


def get_default_printer() -> str:
    needed = wintypes.DWORD(0)
    winspool.GetDefaultPrinterW(None, ctypes.byref(needed))
    if needed.value == 0:
        return ""
    buffer = ctypes.create_unicode_buffer(needed.value)
    if not winspool.GetDefaultPrinterW(buffer, ctypes.byref(needed)):
        _raise_last_error("Default printer could not be read")
    return buffer.value


def list_printers() -> list[str]:
    flags = PRINTER_ENUM_LOCAL | PRINTER_ENUM_CONNECTIONS
    needed = wintypes.DWORD(0)
    returned = wintypes.DWORD(0)
    winspool.EnumPrintersW(flags, None, 4, None, 0, ctypes.byref(needed), ctypes.byref(returned))
    if needed.value == 0:
        return []

    buffer = (ctypes.c_byte * needed.value)()
    ok = winspool.EnumPrintersW(
        flags,
        None,
        4,
        ctypes.cast(buffer, wintypes.LPBYTE),
        needed,
        ctypes.byref(needed),
        ctypes.byref(returned),
    )
    if not ok:
        _raise_last_error("Printer list could not be read")

    class PRINTER_INFO_4W(ctypes.Structure):
        _fields_ = [
            ("pPrinterName", wintypes.LPWSTR),
            ("pServerName", wintypes.LPWSTR),
            ("Attributes", wintypes.DWORD),
        ]

    array_type = PRINTER_INFO_4W * returned.value
    printers = ctypes.cast(buffer, ctypes.POINTER(array_type)).contents
    return sorted({printer.pPrinterName for printer in printers if printer.pPrinterName})


class GdiPrintJob:
    def __init__(self, printer_name: str, document_name: str) -> None:
        self.printer_name = printer_name
        self.document_name = document_name
        self.hdc = None

    def __enter__(self) -> "GdiPrintJob":
        self.hdc = gdi32.CreateDCW("WINSPOOL", self.printer_name, None, None)
        if not self.hdc:
            _raise_last_error(f"Printer '{self.printer_name}' could not be opened")

        docinfo = DOCINFOW(ctypes.sizeof(DOCINFOW), self.document_name, None, None, 0)
        if gdi32.StartDocW(self.hdc, ctypes.byref(docinfo)) <= 0:
            _raise_last_error("Print job could not be started")
        gdi32.SetStretchBltMode(self.hdc, HALFTONE)
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.hdc:
            if exc_type is None:
                gdi32.EndDoc(self.hdc)
            else:
                gdi32.AbortDoc(self.hdc)
            gdi32.DeleteDC(self.hdc)
            self.hdc = None

    def page_area(self) -> PrinterPage:
        return PrinterPage(
            printable_width=gdi32.GetDeviceCaps(self.hdc, HORZRES),
            printable_height=gdi32.GetDeviceCaps(self.hdc, VERTRES),
            offset_x=gdi32.GetDeviceCaps(self.hdc, PHYSICALOFFSETX),
            offset_y=gdi32.GetDeviceCaps(self.hdc, PHYSICALOFFSETY),
            dpi_x=gdi32.GetDeviceCaps(self.hdc, LOGPIXELSX),
            dpi_y=gdi32.GetDeviceCaps(self.hdc, LOGPIXELSY),
        )

    def print_image(
        self,
        image: Image.Image,
        page_size_points: tuple[float, float] | None = None,
        scale_mode: str = "actual",
    ) -> None:
        if gdi32.StartPage(self.hdc) <= 0:
            _raise_last_error("Print page could not be started")
        try:
            area = self.page_area()
            rgb = image.convert("RGB")
            if scale_mode == "fit" or page_size_points is None:
                target_w, target_h = _fit_inside(rgb.width, rgb.height, area.printable_width, area.printable_height)
            else:
                page_width_pt, page_height_pt = page_size_points
                target_w = max(1, int(round(page_width_pt / 72 * area.dpi_x)))
                target_h = max(1, int(round(page_height_pt / 72 * area.dpi_y)))
            x = area.offset_x + max(0, (area.printable_width - target_w) // 2)
            y = area.offset_y + max(0, (area.printable_height - target_h) // 2)
            _stretch_image(self.hdc, rgb, x, y, target_w, target_h)
        finally:
            if gdi32.EndPage(self.hdc) <= 0:
                _raise_last_error("Print page could not be finished")


def _fit_inside(source_w: int, source_h: int, max_w: int, max_h: int) -> tuple[int, int]:
    scale = min(max_w / source_w, max_h / source_h)
    return max(1, int(source_w * scale)), max(1, int(source_h * scale))


def _stretch_image(hdc, image: Image.Image, x: int, y: int, width: int, height: int) -> None:
    row_stride = ((image.width * 3 + 3) // 4) * 4
    raw = image.tobytes("raw", "BGR", row_stride, -1)
    data = ctypes.create_string_buffer(raw)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = image.width
    bmi.bmiHeader.biHeight = image.height
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 24
    bmi.bmiHeader.biCompression = BI_RGB
    bmi.bmiHeader.biSizeImage = len(raw)

    result = gdi32.StretchDIBits(
        hdc,
        x,
        y,
        width,
        height,
        0,
        0,
        image.width,
        image.height,
        ctypes.cast(data, ctypes.c_void_p),
        ctypes.byref(bmi),
        DIB_RGB_COLORS,
        SRCCOPY,
    )
    if result == 0:
        _raise_last_error("Rendered page could not be sent to printer")
