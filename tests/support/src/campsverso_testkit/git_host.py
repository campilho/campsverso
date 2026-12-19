"""O GitHub falso com um repositório git de verdade (o M35, ADR-0106): a prova do projeto.

O `MemoryCodeHost` guarda nomes de arquivos e hashes inventados, e basta para o ciclo de um pedido.
Num projeto, a oficina sai da ponta do ramo dele e a entrega seguinte nasce sobre a mesclagem da
anterior: aqui cada ramo, cada commit e cada mesclagem existem num repositório sem árvore, que a
oficina lê como leria o `origin`. O conflito também é o do git."""

import os
import subprocess
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from campsverso_adapters import MemoryCodeHost
from campsverso_adapters.codehost_memory import Commit
from campsverso_ports import MAIN, CodeHostError, CommitAuthor, MergeConflictError, mergeable

WHEN = "2026-11-16T09:00:00-03:00"


class GitCodeHost(MemoryCodeHost):
    def __init__(self, source: Path, root: Path) -> None:
        """Um clone sem árvore de `source` em `root`: o repositório de fora."""
        super().__init__()
        self.root = root
        subprocess.run(["git", "clone", "-q", "--bare", str(source), str(root)], check=True)
        self.main = self._git("rev-parse", f"refs/heads/{MAIN}")

    def _run(
        self, *args: str, stdin: str | None = None, index: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "Publicador",
            "GIT_AUTHOR_EMAIL": "publicador@exemplo",
            "GIT_AUTHOR_DATE": WHEN,
            "GIT_COMMITTER_NAME": "Publicador",
            "GIT_COMMITTER_EMAIL": "publicador@exemplo",
            "GIT_COMMITTER_DATE": WHEN,
        }
        if index is not None:
            env["GIT_INDEX_FILE"] = str(index)
        return subprocess.run(
            ["git", "-C", str(self.root), "-c", "commit.gpgsign=false", *args],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def _git(self, *args: str, stdin: str | None = None, index: Path | None = None) -> str:
        done = self._run(*args, stdin=stdin, index=index)
        if done.returncode != 0:
            raise CodeHostError(f"git {args[0]}: {done.stderr.strip()[:300]}")
        return done.stdout.strip()

    def _has(self, ancestor: str, commit: str) -> bool:
        return self._run("merge-base", "--is-ancestor", ancestor, commit).returncode == 0

    def files(self, ref: str) -> list[str]:
        """Os arquivos de um ramo ou commit."""
        return self._git("ls-tree", "-r", "--name-only", ref).splitlines()

    def text(self, ref: str, path: str) -> str:
        """O conteúdo de um arquivo num ramo ou commit."""
        return self._git("show", f"{ref}:{path}")

    async def publish_branch(
        self,
        branch: str,
        base: str,
        files: Mapping[str, str | None],
        message: str,
        *,
        fresh: bool = False,
        author: CommitAuthor | None = None,
        join_base: bool = False,
    ) -> str:
        if branch == MAIN:
            raise CodeHostError("ninguém escreve no ramo principal")
        commits = [] if fresh else self.branches.get(branch, [])
        parent = commits[-1].sha if commits else base
        joined = base if join_base and not self._has(base, parent) else None
        index = self.root / "publicador.index"
        self._git("read-tree", base if joined or not commits else parent, index=index)
        for path, text in sorted(files.items()):
            if text is None:
                self._git("update-index", "--force-remove", path, index=index)
                continue
            blob = self._git("hash-object", "-w", "--stdin", stdin=text)
            entry = f"100644,{blob},{path}"
            self._git("update-index", "--add", "--cacheinfo", entry, index=index)
        tree = self._git("write-tree", index=index)
        parents = ["-p", parent, *(["-p", joined] if joined else [])]
        sha = self._git("commit-tree", tree, *parents, "-F", "-", stdin=message)
        self._git("update-ref", f"refs/heads/{branch}", sha)
        self.branches[branch] = [
            *commits,
            Commit(sha, parent, dict(files), message, author, joined),
        ]
        return sha

    async def merge_pull_request(self, number: int, head: str, message: str) -> str:
        pull = await self.pull_request(number)
        if not mergeable(pull.base):
            raise CodeHostError(f"o PR #{number} vai ao {pull.base}: ali só o humano mescla")
        if pull.head != head:
            raise MergeConflictError(f"o PR #{number} já tem outro topo")
        base = self.branches[pull.base][-1].sha
        merged = self._run("merge-tree", "--write-tree", base, head)
        if merged.returncode != 0:
            raise MergeConflictError(f"o PR #{number} conflita com {pull.base}")
        tree = merged.stdout.split()[0]
        sha = self._git("commit-tree", tree, "-p", base, "-p", head, "-F", "-", stdin=message)
        self._git("update-ref", f"refs/heads/{pull.base}", sha)
        self.branches[pull.base].append(Commit(sha, base, {}, message, joined=head))
        self.pulls[number] = replace(pull, state="merged", merge_commit=sha)
        return sha
