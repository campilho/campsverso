"""Os scripts do escritório (ADR-0078). Dependem só dos contratos (ADR-0011)."""

from campsverso_office_script.scripts import (
    DevScript,
    GuardScript,
    ManagerScript,
    TelephonistScript,
    staff,
    staff_for_tests,
    staff_with_line,
)

dev = DevScript.load()  # entry point campsverso.controllers: dev
# entry point campsverso.controllers: escritorio, a fábrica `staff(avatar_id)` (o vigia e o
# telefonista); escritorio_testes, a `staff_for_tests(avatar_id)` (o vigia e o gerente-script);
# escritorio_linha, a `staff_with_line(avatar_id)` (o gerente-script que liga, o soak com a linha)

__all__ = [
    "DevScript",
    "GuardScript",
    "ManagerScript",
    "TelephonistScript",
    "dev",
    "staff",
    "staff_for_tests",
    "staff_with_line",
]
