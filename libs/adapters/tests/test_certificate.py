"""O certificado da rede de casa (o M33, ADR-0104, decisão 3): a autoridade presa aos nomes do Mac
e à rede de casa, e o certificado do gateway."""

import ipaddress
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from campsverso_adapters.certificate import (
    AUTHORITY_CERT,
    AUTHORITY_KEY,
    SERVER_CERT,
    SERVER_KEY,
    CertificateError,
    Issued,
    Names,
    authority,
    covers,
    read_server,
    server,
    write,
)

NOW = datetime(2026, 12, 15, 12, tzinfo=UTC)
MAC = Names(("mac-do-camps.local",), (ipaddress.ip_address("192.168.0.20"),))


def _verify(ca: Issued, leaf: Issued, name: str, when: datetime = NOW) -> None:
    root = x509.load_pem_x509_certificate(ca.cert)
    cert = x509.load_pem_x509_certificate(leaf.cert)
    subject: x509.DNSName | x509.IPAddress
    try:
        subject = x509.IPAddress(ipaddress.ip_address(name))
    except ValueError:
        subject = x509.DNSName(name)
    verifier = PolicyBuilder().store(Store([root])).time(when).build_server_verifier(subject)
    verifier.verify(cert, [])


def test_o_certificado_do_gateway_vale_pelo_nome_e_pelo_endereco() -> None:
    ca = authority(MAC, NOW)
    leaf = server(ca, MAC, NOW)
    _verify(ca, leaf, "mac-do-camps.local")
    _verify(ca, leaf, "192.168.0.20")


def test_o_certificado_vale_um_ano() -> None:
    ca = authority(MAC, NOW)
    leaf = server(ca, MAC, NOW)
    _verify(ca, leaf, "mac-do-camps.local", NOW + timedelta(days=364))
    with pytest.raises(VerificationError):
        _verify(ca, leaf, "mac-do-camps.local", NOW + timedelta(days=366))


def test_a_autoridade_nao_assina_um_banco() -> None:
    """As restrições de nome: se a chave vazar, o certificado de outro nome não vale."""
    ca = authority(MAC, NOW)
    bank = server(ca, Names(("banco.com.br",)), NOW)
    with pytest.raises(VerificationError):
        _verify(ca, bank, "banco.com.br")
    public = server(ca, Names(("mac-do-camps.local",), (ipaddress.ip_address("8.8.8.8"),)), NOW)
    with pytest.raises(VerificationError):
        _verify(ca, public, "8.8.8.8")


def test_o_endereco_novo_da_rede_de_casa_nao_pede_autoridade_nova() -> None:
    ca = authority(MAC, NOW)
    moved = Names(MAC.dns, (ipaddress.ip_address("10.0.0.7"),))
    assert covers(ca, moved)
    _verify(ca, server(ca, moved, NOW), "10.0.0.7")
    assert not covers(ca, Names(("outro-mac.local",)))


def test_um_nome_e_obrigatorio() -> None:
    with pytest.raises(CertificateError):
        Names(())


def test_a_pasta_guarda_as_chaves_so_para_o_dono(tmp_path: Path) -> None:
    folder = tmp_path / "certificado"
    assert write(folder, MAC, NOW)  # a autoridade é nova
    for name, mode in [
        (AUTHORITY_KEY, 0o600),
        (SERVER_KEY, 0o600),
        (AUTHORITY_CERT, 0o644),
        (SERVER_CERT, 0o644),
    ]:
        assert (folder / name).stat().st_mode & 0o777 == mode
    assert folder.stat().st_mode & 0o777 == 0o700
    found = read_server(folder)
    assert found.names == MAC
    assert found.days_left(NOW) == pytest.approx(365, abs=0.01)


def test_renovar_o_certificado_mantem_a_autoridade(tmp_path: Path) -> None:
    write(tmp_path, MAC, NOW)
    before = (tmp_path / AUTHORITY_CERT).read_bytes()
    later = NOW + timedelta(days=340)
    assert not write(tmp_path, MAC, later)
    assert (tmp_path / AUTHORITY_CERT).read_bytes() == before
    assert read_server(tmp_path).days_left(later) == pytest.approx(365, abs=0.01)
    assert write(tmp_path, MAC, later, renew=True)
    assert (tmp_path / AUTHORITY_CERT).read_bytes() != before


def test_outro_nome_do_mac_pede_autoridade_nova(tmp_path: Path) -> None:
    write(tmp_path, MAC, NOW)
    assert write(tmp_path, Names(("mac-novo.local",)), NOW)


def test_sem_o_certificado_o_motivo_diz_o_comando(tmp_path: Path) -> None:
    with pytest.raises(CertificateError, match="make certificado"):
        read_server(tmp_path)
