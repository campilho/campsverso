import plistlib
from pathlib import Path

from tools.saldos.servico import plist


def test_o_agente_roda_de_hora_em_hora_e_nao_leva_chave() -> None:
    agent = plistlib.loads(plist(Path("/repo"), "/opt/uv/uv"))
    assert agent["StartInterval"] == 3600
    assert agent["WorkingDirectory"] == "/repo"
    assert agent["ProgramArguments"][-3:] == ["-m", "tools.saldos.painel", "atualizar"]
    assert "KeepAlive" not in agent  # roda e sai
    assert set(agent["EnvironmentVariables"]) == {"PATH", "PYTHONIOENCODING"}  # as chaves, no .env
