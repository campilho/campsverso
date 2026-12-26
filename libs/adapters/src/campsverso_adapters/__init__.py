"""Adaptadores das portas. Único lugar, além dos main.py, com SDKs externos (princípio 3)."""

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
