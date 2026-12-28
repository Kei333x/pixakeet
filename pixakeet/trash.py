"""Spostamento nel Cestino di Windows. Se il Cestino non può accogliere il file si rifiuta,
invece di eliminarlo per sempre come farebbe Windows da solo."""
import ctypes
import os
import shutil
import sys
from ctypes import wintypes

from .i18n import tr

if sys.platform == "win32":
    import winreg

DRIVE_FIXED = 3
FO_DELETE = 3
FLAGS = 0x0004 | 0x0010 | 0x0040 | 0x0400 | 0x4000  # SILENT, NOCONFIRMATION, ALLOWUNDO, NOERRORUI, WANTNUKEWARNING
POLICIES = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
BITBUCKET = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"


class TrashError(OSError):
    pass


class _FileOp(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("func", wintypes.UINT), ("source", ctypes.c_void_p),
                ("target", ctypes.c_void_p), ("flags", ctypes.c_ushort), ("aborted", wintypes.BOOL),
                ("mappings", ctypes.c_void_p), ("title", wintypes.LPCWSTR)]


class _BinInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("bytes", ctypes.c_longlong), ("items", ctypes.c_longlong)]


def _bin_settings(root):
    """(elimina subito, capacità in MB) scelti dall'utente per quell'unità; None se mai toccati."""
    volume = ctypes.create_unicode_buffer(64)
    if not ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(root, volume, 64):
        return None, None
    guid = volume.value.rstrip("\\").rpartition("Volume")[2]
    values = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{BITBUCKET}\\{guid}") as key:
            for name in ("NukeOnDelete", "MaxCapacity"):
                try:
                    values.append(winreg.QueryValueEx(key, name)[0])
                except OSError:
                    values.append(None)
    except OSError:
        return None, None
    return tuple(values)


def _forbidden_by_policy():
    """Criterio di sistema «Non spostare i file eliminati nel Cestino»."""
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, POLICIES) as key:
                if winreg.QueryValueEx(key, "NoRecycleFiles")[0]:
                    return True
        except OSError:
            continue
    return False


def why_unavailable(path):
    """Testo del motivo per cui il file non può finire nel Cestino, oppure None."""
    if sys.platform != "win32":
        return tr("il Cestino è disponibile solo su Windows")
    path = os.path.abspath(path)
    root = ctypes.create_unicode_buffer(len(path) + 2)
    if not ctypes.windll.kernel32.GetVolumePathNameW(path, root, len(root)):
        return tr("unità non riconosciuta")
    info = _BinInfo(ctypes.sizeof(_BinInfo))
    if ctypes.windll.kernel32.GetDriveTypeW(root.value) != DRIVE_FIXED or \
            ctypes.windll.shell32.SHQueryRecycleBinW(root.value, ctypes.byref(info)):
        return tr("questa unità non ha il Cestino")
    nuke, capacity = _bin_settings(root.value)
    if nuke or _forbidden_by_policy():
        return tr("il Cestino è disattivato per questa unità")
    # senza una scelta dell'utente Windows riserva almeno il 5% dell'unità
    limit = capacity * 1024 * 1024 if capacity else shutil.disk_usage(root.value).total // 20
    if os.path.getsize(path) > limit:
        return tr("il file è troppo grande per il Cestino")
    return None


def send(path):
    """Sposta il file nel Cestino o solleva TrashError lasciandolo dov'è."""
    path = os.path.abspath(path)
    reason = why_unavailable(path)
    if reason:
        raise TrashError(reason)
    if len(path) >= 260:
        raise TrashError(tr("percorso troppo lungo per il Cestino"))
    source = ctypes.create_unicode_buffer(path + "\0")  # l'elenco finisce con due zeri
    operation = _FileOp(None, FO_DELETE, ctypes.addressof(source), None, FLAGS, False, None, None)
    ole32 = ctypes.windll.ole32
    initialized = ole32.CoInitializeEx(None, 2) >= 0
    try:
        code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    finally:
        if initialized:
            ole32.CoUninitialize()
    if code or operation.aborted or os.path.exists(path):
        raise TrashError(tr("il file è aperto in un altro programma o protetto"))
