"""Adaptadores das portas. Único lugar, além dos main.py, com SDKs externos (princípio 3).

Cada nome só é importado quando alguém o pede (PEP 562): um programa carrega os adaptadores que usa,
e não o SDK dos outros. Um nome novo entra em três lugares: no import para os tipos, em `_NAMES` e
em `__all__`; o `test_lazy_imports.py` confere que os três combinam.
"""

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from campsverso_adapters.archive_jsonl import ArchivedFacts, JsonlArchive, read_world_archive
    from campsverso_adapters.blobs import DiskBlobStore, MemoryBlobStore
    from campsverso_adapters.bus_memory import InMemoryBus, subject_matches
    from campsverso_adapters.bus_nats import NatsBus, StreamSpec
    from campsverso_adapters.bus_validating import ContractViolationError, ValidatingBus
    from campsverso_adapters.clocks import FakeWallClock, SystemWallClock
    from campsverso_adapters.codehost_github import GitHubApp, GitHubCodeHost
    from campsverso_adapters.codehost_memory import MemoryCodeHost
    from campsverso_adapters.contract_validation import ContractValidator, Problem
    from campsverso_adapters.documents import ProcessDocumentReader
    from campsverso_adapters.flags_yaml import YamlFlags
    from campsverso_adapters.git_patch import files_after_patch
    from campsverso_adapters.identity_file import FileIdentity, IdentityFileError, ScryptCost
    from campsverso_adapters.ids import SequentialUuid7Ids, Uuid7Ids
    from campsverso_adapters.knowledge_sqlite import SqliteKnowledge
    from campsverso_adapters.memory_sqlite import SqliteMemory, moved_copy
    from campsverso_adapters.model_anthropic import AnthropicModel
    from campsverso_adapters.model_direct import GeminiModel, OpenAIModel
    from campsverso_adapters.model_metered import MeteredModel, ModelPrices, cost_usd
    from campsverso_adapters.model_openrouter import OpenRouterModel
    from campsverso_adapters.model_recording import RecordingMode, RecordingModel
    from campsverso_adapters.model_routes import (
        direct_upstreams,
        key_variable,
        model_port,
        provider_of,
    )
    from campsverso_adapters.phone_ledger import MemoryPhoneLedger, SqlitePhoneLedger
    from campsverso_adapters.phone_robot import (
        MemoryDaySummary,
        MemoryPhoneCheck,
        RobotDaySummary,
        RobotPhoneCheck,
    )
    from campsverso_adapters.phone_telegram import TelegramPhone
    from campsverso_adapters.realtime_memory import MemoryClient, MemoryRealtime
    from campsverso_adapters.settings import (
        BudgetSettings,
        EnvSettings,
        GatewaySettings,
        MindSettings,
        WorldSettings,
        for_world,
        helper_minds_as_default,
        load_env,
        load_roles,
        load_world,
        newest_office,
        world_with_minds,
    )
    from campsverso_adapters.store_sqlite import SqliteWorldStore
    from campsverso_adapters.telemetry import JsonTelemetry, MemoryTelemetry
else:
    # Fora da vista do pyright: com um `__getattr__` à mostra, ele aceitaria qualquer nome.
    def __getattr__(name: str) -> object:
        module = _MODULE_OF.get(name)
        if module is None:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
        value = getattr(import_module(f"{__name__}.{module}"), name)
        globals()[name] = value  # o próximo acesso não passa mais por aqui
        return value


# O módulo de cada nome, para o import sob demanda.
_NAMES = {
    "archive_jsonl": ("ArchivedFacts", "JsonlArchive", "read_world_archive"),
    "blobs": ("DiskBlobStore", "MemoryBlobStore"),
    "bus_memory": ("InMemoryBus", "subject_matches"),
    "bus_nats": ("NatsBus", "StreamSpec"),
    "bus_validating": ("ContractViolationError", "ValidatingBus"),
    "clocks": ("FakeWallClock", "SystemWallClock"),
    "codehost_github": ("GitHubApp", "GitHubCodeHost"),
    "codehost_memory": ("MemoryCodeHost",),
    "contract_validation": ("ContractValidator", "Problem"),
    "documents": ("ProcessDocumentReader",),
    "flags_yaml": ("YamlFlags",),
    "git_patch": ("files_after_patch",),
    "identity_file": ("FileIdentity", "IdentityFileError", "ScryptCost"),
    "ids": ("SequentialUuid7Ids", "Uuid7Ids"),
    "knowledge_sqlite": ("SqliteKnowledge",),
    "memory_sqlite": ("SqliteMemory", "moved_copy"),
    "model_anthropic": ("AnthropicModel",),
    "model_direct": ("GeminiModel", "OpenAIModel"),
    "model_metered": ("MeteredModel", "ModelPrices", "cost_usd"),
    "model_openrouter": ("OpenRouterModel",),
    "model_recording": ("RecordingMode", "RecordingModel"),
    "model_routes": ("direct_upstreams", "key_variable", "model_port", "provider_of"),
    "phone_ledger": ("MemoryPhoneLedger", "SqlitePhoneLedger"),
    "phone_robot": ("MemoryDaySummary", "MemoryPhoneCheck", "RobotDaySummary", "RobotPhoneCheck"),
    "phone_telegram": ("TelegramPhone",),
    "realtime_memory": ("MemoryClient", "MemoryRealtime"),
    "settings": (
        "BudgetSettings",
        "EnvSettings",
        "GatewaySettings",
        "MindSettings",
        "WorldSettings",
        "for_world",
        "helper_minds_as_default",
        "load_env",
        "load_roles",
        "load_world",
        "newest_office",
        "world_with_minds",
    ),
    "store_sqlite": ("SqliteWorldStore",),
    "telemetry": ("JsonTelemetry", "MemoryTelemetry"),
}
_MODULE_OF = {name: module for module, names in _NAMES.items() for name in names}

__all__ = [
    "AnthropicModel",
    "ArchivedFacts",
    "BudgetSettings",
    "ContractValidator",
    "ContractViolationError",
    "DiskBlobStore",
    "EnvSettings",
    "FakeWallClock",
    "FileIdentity",
    "GatewaySettings",
    "GeminiModel",
    "GitHubApp",
    "GitHubCodeHost",
    "IdentityFileError",
    "InMemoryBus",
    "JsonTelemetry",
    "JsonlArchive",
    "MemoryBlobStore",
    "MemoryClient",
    "MemoryCodeHost",
    "MemoryDaySummary",
    "MemoryPhoneCheck",
    "MemoryPhoneLedger",
    "MemoryRealtime",
    "MemoryTelemetry",
    "MeteredModel",
    "MindSettings",
    "ModelPrices",
    "NatsBus",
    "OpenAIModel",
    "OpenRouterModel",
    "Problem",
    "ProcessDocumentReader",
    "RecordingMode",
    "RecordingModel",
    "RobotDaySummary",
    "RobotPhoneCheck",
    "ScryptCost",
    "SequentialUuid7Ids",
    "SqliteKnowledge",
    "SqliteMemory",
    "SqlitePhoneLedger",
    "SqliteWorldStore",
    "StreamSpec",
    "SystemWallClock",
    "TelegramPhone",
    "Uuid7Ids",
    "ValidatingBus",
    "WorldSettings",
    "YamlFlags",
    "cost_usd",
    "direct_upstreams",
    "files_after_patch",
    "for_world",
    "helper_minds_as_default",
    "key_variable",
    "load_env",
    "load_roles",
    "load_world",
    "model_port",
    "moved_copy",
    "newest_office",
    "provider_of",
    "read_world_archive",
    "subject_matches",
    "world_with_minds",
]
