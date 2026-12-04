"""Generate a local-only CA and localhost certificate without system trust changes."""
import ipaddress
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from backend.app.config import ROOT


def valid_identity(folder: Path, timestamp: datetime):
    """Keep a complete key and trust chain only while usable for the rehearsal."""
    try:
        ca = x509.load_pem_x509_certificate((folder / 'ca.pem').read_bytes())
        cert = x509.load_pem_x509_certificate((folder / 'localhost.pem').read_bytes())
        key = serialization.load_pem_private_key((folder / 'localhost.key').read_bytes(), password=None)
        if key.public_key().public_numbers() != cert.public_key().public_numbers():
            return False
        verifier = PolicyBuilder().store(Store([ca])).time(timestamp + timedelta(hours=1)).build_server_verifier(x509.DNSName('localhost'))
        verifier.verify(cert, [])
        return cert.not_valid_before_utc <= timestamp and ca.not_valid_before_utc <= timestamp
    except (OSError, ValueError, TypeError, VerificationError):
        return False


def ensure_identity(folder: Path, rotate=False):
    """Generate or renew a CA and server identity only under this checkout's .local."""
    folder = folder.resolve()
    if not folder.is_relative_to((ROOT / '.local').resolve()):
        raise ValueError('Local TLS identities must stay under .local')
    timestamp = datetime.now(timezone.utc)
    if not rotate and valid_identity(folder, timestamp):
        return False
    folder.mkdir(parents=True, exist_ok=True)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Attendance local test CA')])
    ca = x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(timestamp-timedelta(minutes=1)).not_valid_after(timestamp+timedelta(days=30)).add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False).add_extension(x509.KeyUsage(True,False,False,False,False,True,True,None,None), critical=True).sign(ca_key, hashes.SHA256())
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'localhost')])
    cert = x509.CertificateBuilder().subject_name(name).issuer_name(ca_name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(timestamp-timedelta(minutes=1)).not_valid_after(timestamp+timedelta(days=7)).add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True).add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False).add_extension(x509.KeyUsage(True,False,True,False,False,False,False,None,None), critical=True).add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost'), x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False).add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False).sign(ca_key, hashes.SHA256())
    (folder / 'ca.pem').write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    (folder / 'localhost.pem').write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder / 'localhost.key').write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rotate', action='store_true', help='Replace this project’s generated local test certificate')
    args = parser.parse_args()
    changed = ensure_identity(ROOT / '.local' / 'tls', args.rotate)
    if changed:
        print('Created or renewed the local test certificate. Use .local/tls/ca.pem as the trusted CA for this local endpoint.')
    else:
        print('The current local certificate and key pass the expiry and trust checks.')


if __name__ == '__main__': main()
