#!/usr/bin/python3

import ctypes
import errno
import socket

SIOCGMIIPHY = 0x8947
SIOCGMIIREG = 0x8948


class MiiIoctlData(ctypes.Structure):
    _fields_ = [
        ("phy_id", ctypes.c_ushort),
        ("reg_num", ctypes.c_ushort),
        ("val_in", ctypes.c_ushort),
        ("val_out", ctypes.c_ushort),
    ]


class Ifreq(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char * 16),
        ("data", ctypes.c_void_p),
        ("padding", ctypes.c_ubyte * 16),
    ]


libc = ctypes.CDLL(None, use_errno=True)
libc.ioctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_void_p]
libc.ioctl.restype = ctypes.c_int


def ioctl_error():
    error = ctypes.get_errno()
    return OSError(error, errno.errorcode.get(error, "ioctl failed"))


def read_register(sock, ifreq, mii, phy_id, reg_num):
    mii.phy_id = phy_id
    mii.reg_num = reg_num
    if libc.ioctl(sock.fileno(), SIOCGMIIREG, ctypes.byref(ifreq)) < 0:
        raise ioctl_error()
    return mii.val_out


mii = MiiIoctlData()
ifreq = Ifreq()
ifreq.name = b"eth0"
ifreq.data = ctypes.addressof(mii)

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    if libc.ioctl(sock.fileno(), SIOCGMIIPHY, ctypes.byref(ifreq)) < 0:
        raise ioctl_error()

    phy_id = mii.phy_id
    print("MDIO PHY address:", phy_id)

    registers = (
        (0, "BMCR"),
        (1, "BMSR"),
        (2, "PHY ID1"),
        (3, "PHY ID2"),
        (4, "Advertisement"),
        (5, "Link partner ability"),
    )
    for reg, name in registers:
        value = read_register(sock, ifreq, mii, phy_id, reg)
        print(f"PHY {phy_id:02d} reg {reg:02d} {name}: 0x{value:04x}")

    print("Second BMSR read:", f"0x{read_register(sock, ifreq, mii, phy_id, 1):04x}")

    for reg in (0, 1, 2, 5, 6):
        value = read_register(sock, ifreq, mii, 16, reg)
        print(f"AC300 config PHY 16 reg {reg:02d}: 0x{value:04x}")
