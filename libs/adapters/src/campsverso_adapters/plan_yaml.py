"""O `plano.yaml` de um projeto lido como dado (o M35, ADR-0106): o publicador o recebe pronto."""

import yaml


def parse_plan(text: str) -> object:
    """O documento do plano; um YAML que não se lê vira `ValueError`, sem o texto do arquivo."""
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"o plano não é um YAML válido: {type(error).__name__}") from None
