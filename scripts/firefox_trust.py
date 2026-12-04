"""Prepare a disposable Windows Firefox profile with the generated local CA."""

import argparse
import ctypes
import os
from pathlib import Path

from backend.app.config import ROOT


class CertificateTrust(ctypes.Structure):
    _fields_ = [
        ("ssl_flags", ctypes.c_uint),
        ("email_flags", ctypes.c_uint),
        ("object_flags", ctypes.c_uint),
    ]


def install_test_ca(executable: Path, ca: Path, profile: Path):
    """Populate the profile's NSS database before Firefox launches."""
    executable, ca, profile = (path.resolve() for path in (executable, ca, profile))
    if not executable.is_relative_to((ROOT / ".tools" / "playwright").resolve()):
        raise ValueError("Use the dedicated Playwright Firefox installation")
    if not ca.is_relative_to((ROOT / ".local").resolve()) or ca.name != "ca.pem":
        raise ValueError("Use the generated test CA under .local")
    if profile.parent != ca.parent or profile.name != "firefox-profile":
        raise ValueError("Use a new profile next to the run's generated test CA")
    profile.mkdir()

    with os.add_dll_directory(executable.parent):
        nss = ctypes.CDLL(str(executable.parent / "nss3.dll"))
        number, pointer, string = ctypes.c_int, ctypes.c_void_p, ctypes.c_char_p
        trust_pointer = ctypes.POINTER(CertificateTrust)
        signatures = {
            "NSS_InitReadWrite": (number, [string]),
            "NSS_Shutdown": (number, []),
            "PORT_GetError": (number, []),
            "PK11_GetInternalKeySlot": (pointer, []),
            "PK11_FreeSlot": (None, [pointer]),
            "PK11_NeedUserInit": (number, [pointer]),
            "PK11_InitPin": (number, [pointer, string, string]),
            "CERT_DecodeCertFromPackage": (pointer, [string, number]),
            "CERT_DestroyCertificate": (None, [pointer]),
            "CERT_GetDefaultCertDB": (pointer, []),
            "CERT_DecodeTrustString": (number, [trust_pointer, string]),
            "PK11_ImportCert": (number, [pointer, pointer, ctypes.c_ulong, string, number]),
            "CERT_ChangeCertTrust": (number, [pointer, pointer, trust_pointer]),
        }
        for name, (return_type, arguments) in signatures.items():
            operation = getattr(nss, name)
            operation.restype, operation.argtypes = return_type, arguments

        def require(condition, name):
            if not condition:
                raise RuntimeError(f"Firefox profile {name} failed (NSS error {nss.PORT_GetError()})")

        require(nss.NSS_InitReadWrite(os.fsencode(f"sql:{profile}")) == 0, "initialization")
        slot, certificate = None, None
        try:
            slot = nss.PK11_GetInternalKeySlot()
            require(slot, "key slot access")
            if nss.PK11_NeedUserInit(slot):
                require(nss.PK11_InitPin(slot, None, b"") == 0, "key slot initialization")
            certificate_data = ca.read_bytes()
            certificate = nss.CERT_DecodeCertFromPackage(certificate_data, len(certificate_data))
            require(certificate, "test CA decoding")
            trust = CertificateTrust()
            # NSS C,, trusts this authority for websites only.
            require(nss.CERT_DecodeTrustString(ctypes.byref(trust), b"C,,") == 0, "trust decoding")
            nickname = b"Attendance local test CA"
            require(nss.PK11_ImportCert(slot, certificate, 0, nickname, 0) == 0, "test CA import")
            db = nss.CERT_GetDefaultCertDB()
            require(nss.CERT_ChangeCertTrust(db, certificate, ctypes.byref(trust)) == 0, "trust update")
        finally:
            if certificate:
                nss.CERT_DestroyCertificate(certificate)
            if slot:
                nss.PK11_FreeSlot(slot)
            require(nss.NSS_Shutdown() == 0, "database shutdown")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("ca", type=Path)
    parser.add_argument("profile", type=Path)
    if os.name != "nt":
        parser.error("The tested Firefox profile setup requires Windows")
    args = parser.parse_args()
    install_test_ca(args.executable, args.ca, args.profile)


if __name__ == "__main__":
    main()
