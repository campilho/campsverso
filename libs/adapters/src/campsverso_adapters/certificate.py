"""O certificado da rede de casa (o M33, ADR-0104, decisão 3): uma autoridade nossa e o certificado
do gateway, pela biblioteca `cryptography`.

A autoridade tem as restrições de nome do X.509: só assina o nome do Mac na rede (`<nome>.local`)
e os endereços da rede de casa (os privados, da RFC 1918), e nunca um nome ou um endereço da
internet. Se a chave dela vazar, ela não assina um banco. Os endereços privados, e não só o do Mac
hoje, porque o roteador pode dar outro endereço ao Mac amanhã: o certificado novo do gateway sai
da mesma autoridade, sem reinstalar nada no tablet nem no celular.

As chaves são de curva elíptica (P-256). O certificado do gateway vale um ano; a autoridade, cinco.
"""

import ipaddress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

type Address = ipaddress.IPv4Address | ipaddress.IPv6Address
type Network = ipaddress.IPv4Network | ipaddress.IPv6Network

AUTHORITY_DAYS = 5 * 365
SERVER_DAYS = 365
WARN_DAYS = 30  # o `make conferir` avisa um mês antes (o plano do M33, §4)
# A rede de casa: os endereços privados (RFC 1918). Nenhum é da internet.
HOME_NETWORKS: tuple[Network, ...] = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
# Os arquivos, numa pasta fora do git (`privado/certificado`).
AUTHORITY_KEY, AUTHORITY_CERT = "autoridade.key", "autoridade.crt"
SERVER_KEY, SERVER_CERT = "gateway.key", "gateway.crt"


class CertificateError(Exception):
    """O certificado falta, não se lê ou não serve."""


@dataclass(frozen=True, slots=True)
class Names:
    """Os nomes do Mac na rede: o `.local` e os endereços."""

    dns: tuple[str, ...]
    ips: tuple[Address, ...] = ()

    def __post_init__(self) -> None:
        if not self.dns:
            raise CertificateError("o certificado precisa de um nome")


@dataclass(frozen=True, slots=True)
class Issued:
    """Uma chave e o certificado dela, em PEM."""

    key: bytes
    cert: bytes


def _key() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


def _pem(key: ec.EllipticCurvePrivateKey) -> bytes:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def _networks(names: Names) -> list[Network]:
    """Os endereços que a autoridade pode assinar: a rede de casa e os dados à parte."""
    nets = list(HOME_NETWORKS)
    for ip in names.ips:
        if not any(ip in net for net in nets):
            nets.append(ipaddress.ip_network(ip))
    return nets


def authority(names: Names, now: datetime, days: int = AUTHORITY_DAYS) -> Issued:
    """A autoridade local, presa aos nomes do Mac e à rede de casa."""
    key = _key()
    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Campsverso"),
            x509.NameAttribute(NameOID.COMMON_NAME, f"Campsverso, a autoridade de {names.dns[0]}"),
        ]
    )
    permitted: list[x509.GeneralName] = [x509.DNSName(name) for name in names.dns]
    permitted += [x509.IPAddress(net) for net in _networks(names)]
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.NameConstraints(permitted_subtrees=permitted, excluded_subtrees=None),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )
    return Issued(_pem(key), cert.public_bytes(serialization.Encoding.PEM))


def server(by: Issued, names: Names, now: datetime, days: int = SERVER_DAYS) -> Issued:
    """O certificado do gateway, assinado pela autoridade."""
    ca_key = serialization.load_pem_private_key(by.key, password=None)
    if not isinstance(ca_key, ec.EllipticCurvePrivateKey):
        raise CertificateError("a chave da autoridade não é de curva elíptica")
    ca_cert = x509.load_pem_x509_certificate(by.cert)
    key = _key()
    alt: list[x509.GeneralName] = [x509.DNSName(name) for name in names.dns]
    alt += [x509.IPAddress(ip) for ip in names.ips]
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names.dns[0])]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(min(now + timedelta(days=days), ca_cert.not_valid_after_utc))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectAlternativeName(alt), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )
    return Issued(_pem(key), cert.public_bytes(serialization.Encoding.PEM))


def covers(by: Issued, names: Names) -> bool:
    """A autoridade pode assinar estes nomes? (Um nome novo do Mac pede uma autoridade nova.)"""
    cert = x509.load_pem_x509_certificate(by.cert)
    try:
        constraints = cert.extensions.get_extension_for_class(x509.NameConstraints).value
    except x509.ExtensionNotFound:
        return True
    subtrees = constraints.permitted_subtrees or []
    dns = {str(n.value).lower() for n in subtrees if isinstance(n, x509.DNSName)}
    nets = [
        n.value
        for n in subtrees
        if isinstance(n, x509.IPAddress)
        and isinstance(n.value, ipaddress.IPv4Network | ipaddress.IPv6Network)
    ]
    return all(name.lower() in dns for name in names.dns) and all(
        any(ip in net for net in nets) for ip in names.ips
    )


@dataclass(frozen=True, slots=True)
class ServerCertificate:
    """O que o gateway e o `make conferir` leem do certificado: os nomes e a validade."""

    cert: Path
    key: Path
    names: Names
    expires: datetime

    def days_left(self, now: datetime) -> float:
        return (self.expires - now).total_seconds() / 86400


def read_server(folder: Path) -> ServerCertificate:
    """O certificado do gateway na pasta. Levanta CertificateError se faltar ou não se ler."""
    cert_path, key_path = folder / SERVER_CERT, folder / SERVER_KEY
    for path in (cert_path, key_path):
        if not path.is_file():
            raise CertificateError(f"falta {path}; rode `make certificado`")
    try:
        cert = x509.load_pem_x509_certificates(cert_path.read_bytes())[0]
        alt = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except (ValueError, x509.ExtensionNotFound) as error:
        raise CertificateError(f"{cert_path} não se lê: {error}") from error
    names = Names(
        tuple(alt.get_values_for_type(x509.DNSName)) or ("?",),
        tuple(
            ip
            for ip in alt.get_values_for_type(x509.IPAddress)
            if isinstance(ip, ipaddress.IPv4Address | ipaddress.IPv6Address)
        ),
    )
    return ServerCertificate(cert_path, key_path, names, cert.not_valid_after_utc)


def read_authority(folder: Path) -> Issued | None:
    """A autoridade da pasta, se houver."""
    key, cert = folder / AUTHORITY_KEY, folder / AUTHORITY_CERT
    if not key.is_file() or not cert.is_file():
        return None
    return Issued(key.read_bytes(), cert.read_bytes())


def _write(path: Path, data: bytes, mode: int) -> None:
    path.write_bytes(data)
    path.chmod(mode)


def write(folder: Path, names: Names, now: datetime | None = None, renew: bool = False) -> bool:
    """A autoridade (se ainda não houver, ou se `renew`, ou se ela não cobrir os nomes) e o
    certificado do gateway, na pasta, com as chaves em 600. Devolve se a autoridade é nova: aí
    ela precisa ser instalada de novo nos aparelhos."""
    when = now or datetime.now(UTC)
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    ca = None if renew else read_authority(folder)
    fresh = ca is None or not covers(ca, names)
    if ca is None or fresh:
        ca = authority(names, when)
        _write(folder / AUTHORITY_KEY, ca.key, 0o600)
        _write(folder / AUTHORITY_CERT, ca.cert, 0o644)
    issued = server(ca, names, when)
    _write(folder / SERVER_KEY, issued.key, 0o600)
    _write(folder / SERVER_CERT, issued.cert + ca.cert, 0o644)  # a cadeia: o gateway e a autoridade
    return fresh
