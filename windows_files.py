import ctypes
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
from pathlib import Path
from stat import FILE_ATTRIBUTE_DIRECTORY, FILE_ATTRIBUTE_REPARSE_POINT


FILE_READ_ATTRIBUTES = 0x80
DELETE = 0x10000
FILE_SHARE_READ = 1
FILE_SHARE_WRITE = 2
FILE_SHARE_DELETE = 4
OPEN_EXISTING = 3
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
FILE_RENAME_INFO_CLASS = 3
INVALID_HANDLE = wintypes.HANDLE(-1).value

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
]
kernel.CreateFileW.restype = wintypes.HANDLE
kernel.CloseHandle.argtypes = [wintypes.HANDLE]
kernel.CloseHandle.restype = wintypes.BOOL


class FileInformation(ctypes.Structure):
    _fields_ = [
        ("attributes", wintypes.DWORD),
        ("created", wintypes.FILETIME),
        ("accessed", wintypes.FILETIME),
        ("modified", wintypes.FILETIME),
        ("volume", wintypes.DWORD),
        ("size_high", wintypes.DWORD),
        ("size_low", wintypes.DWORD),
        ("links", wintypes.DWORD),
        ("index_high", wintypes.DWORD),
        ("index_low", wintypes.DWORD),
    ]


class RenameInformation(ctypes.Structure):
    _fields_ = [
        ("replace_existing", wintypes.DWORD),
        ("directory", wintypes.HANDLE),
        ("name_length", wintypes.DWORD),
        ("name", wintypes.WCHAR * 1),
    ]


kernel.GetFileInformationByHandle.argtypes = [
    wintypes.HANDLE, ctypes.POINTER(FileInformation),
]
kernel.GetFileInformationByHandle.restype = wintypes.BOOL
kernel.SetFileInformationByHandle.argtypes = [
    wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
]
kernel.SetFileInformationByHandle.restype = wintypes.BOOL


@contextmanager
def open_entry(path: Path, *, directory: bool, locked: bool = True):
    """Open the entry itself and optionally exclude write and delete access."""
    access = FILE_READ_ATTRIBUTES
    share = FILE_SHARE_READ
    if locked and not directory:
        access |= DELETE
    if not locked:
        share |= FILE_SHARE_WRITE | FILE_SHARE_DELETE
    handle = kernel.CreateFileW(
        str(path), access, share, None, OPEN_EXISTING,
        FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS, None,
    )
    if handle == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = FileInformation()
        if not kernel.GetFileInformationByHandle(handle, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        if info.attributes & FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError(f"links and reparse points are blocked ({path.name})")
        if bool(info.attributes & FILE_ATTRIBUTE_DIRECTORY) != directory:
            raise OSError(f"entry type changed ({path.name})")
        identity = (info.volume, (info.index_high << 32) | info.index_low)
        if not identity[1]:
            raise OSError(f"file system did not return a stable identity ({path.name})")
        yield handle, identity
    finally:
        kernel.CloseHandle(handle)


def read_identity(path: Path, *, directory: bool) -> tuple[int, int]:
    # Use the same Windows identifier format at preview time and at move time.
    with open_entry(path, directory=directory, locked=False) as (_, identity):
        return identity


def rename_entry(source_handle, destination: Path) -> None:
    encoded = str(destination).encode("utf-16-le", errors="surrogatepass")
    size = max(ctypes.sizeof(RenameInformation), RenameInformation.name.offset + len(encoded) + 2)
    buffer = ctypes.create_string_buffer(size)
    info = RenameInformation.from_buffer(buffer)
    info.name_length = len(encoded)
    ctypes.memmove(ctypes.addressof(buffer) + RenameInformation.name.offset, encoded, len(encoded))
    if not kernel.SetFileInformationByHandle(source_handle, FILE_RENAME_INFO_CLASS, buffer, size):
        raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def lock_folder(folder: Path, expected_identity: tuple[int, int]):
    with ExitStack() as stack:
        # Open ancestors in order so a path cannot be redirected while in use.
        for parent in reversed(folder.parents):
            stack.enter_context(open_entry(parent, directory=True))
        _, identity = stack.enter_context(open_entry(folder, directory=True))
        if identity != expected_identity:
            raise OSError("selected folder changed after preview")
        yield


def move_file(source: Path, destination: Path, expected_identity: tuple[int, int]) -> None:
    with open_entry(source, directory=False) as (source_handle, identity):
        if identity != expected_identity:
            raise OSError("source file changed after preview")
        destination.parent.mkdir(exist_ok=True)
        with open_entry(destination.parent, directory=True):
            rename_entry(source_handle, destination)
