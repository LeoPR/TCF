"""Verifica os links relativos da documentação pública.

O Git ignora os laboratórios locais, com exceções nominais para notas de
referência. Um diretório só chega ao clone se contiver algum arquivo publicável.
ADRs aceitos são imutáveis e têm uma verificação separada.
"""
from __future__ import annotations

import re
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# Só links relativos: `http`, `mailto` e âncoras puras não são deste teste.
_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")

_NUL = chr(0)


def _ignorados(alvos: list[str]) -> set[str]:
    """Quais destes caminhos o `.gitignore` cobre, perguntando ao git num lote só.

    O `-z` não é detalhe de estilo. Sem ele o git **cita** a saída (`core.quotepath`) e
    devolve `"experiments/lab/.../caminho com acento"`, com aspas e escapes: nada casava com
    a entrada, a interseção dava zero, e o teste **passava por engano**. Com `-z` a entrada e
    a saída são separadas por NUL e vêm literais.
    """
    if not alvos:
        return set()
    r = subprocess.run(["git", "check-ignore", "-z", "--stdin"], cwd=RAIZ,
                       input=_NUL.join(alvos) + _NUL, capture_output=True, text=True)
    if r.returncode not in (0, 1):     # 0 = achou ignorados, 1 = nenhum, outro = erro
        pytest.skip("git indisponível: este gate depende do `check-ignore`")
    return {x.replace("\\", "/") for x in r.stdout.split(_NUL) if x}


@lru_cache(maxsize=1)
def _diretorios_publicaveis() -> set[str]:
    """Inclui arquivos novos da revisão e descarta diretórios vazios ou só locais."""
    arquivos = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=RAIZ,
    )
    return {
        pai.as_posix()
        for nome in arquivos.decode("utf-8").split(_NUL)
        if nome and (RAIZ / nome).is_file()
        for pai in Path(nome).parents
    }


def _inalcancavel(alvo: str, ignorados: set[str]) -> bool:
    """Quem clonar o repositório não consegue abrir isto."""
    a = alvo.rstrip("/")
    if a in ignorados:
        return True                    # o `.gitignore` cobre: nunca chega no clone
    if (RAIZ / a).is_dir():
        return a not in _diretorios_publicaveis()
    return not (RAIZ / a).is_file()


def _paginas() -> list[Path]:
    todas = [RAIZ / n for n in ("README.md", "README.pt-BR.md", "README.pypi.md",
                                "CONTRIBUTING.md", "CONTRIBUTING.pt-BR.md",
                                "STATUS.md", "ROADMAP.md", "MAP.md", "AGENTS.md", "INDEX.md",
                                "CHANGELOG.md")]
    todas += sorted((RAIZ / "docs").rglob("*.md"))
    vistas, saida = set(), []
    for p in todas:
        if not p.is_file():
            continue
        rel = str(p.relative_to(RAIZ)).replace("\\", "/")
        if rel in vistas or rel.startswith("docs/adr/"):
            continue
        vistas.add(rel)
        saida.append(p)
    return saida


def _links(paginas: list[Path]) -> list[tuple[str, str, int, str, str]]:
    """`(alvo, pagina, linha, rotulo, destino)` de cada link relativo."""
    out = []
    for p in paginas:
        rel = str(p.relative_to(RAIZ)).replace("\\", "/")
        texto = p.read_text(encoding="utf-8")
        for m in _LINK.finditer(texto):
            destino = m.group(2).split("#")[0].strip()
            if not destino or destino.startswith(("http://", "https://", "mailto:")):
                continue
            try:
                alvo = str((p.parent / destino).resolve().relative_to(RAIZ))
            except ValueError:
                continue               # aponta pra fora do repo: outro assunto
            out.append((alvo.replace("\\", "/"), rel,
                        texto[:m.start()].count("\n") + 1, m.group(1)[:40], destino))
    return out


def test_o_proprio_gate_enxerga_o_gitignore():
    """Guarda do guarda: um caminho que o `.gitignore` cobre TEM de ser detectado.

    Sem isto o teste principal vira decoração. Ele já passou verde uma vez com o conjunto de
    ignorados vazio, porque a saída do git vinha citada e nenhuma comparação casava.
    """
    alvo = "experiments/lab/dirty/old/refuted/2026-06-16-staged-and-ordering-brotli"
    if not (RAIZ / alvo).exists():
        pytest.skip("o lab de referência não está nesta cópia de trabalho")
    ignorados = _ignorados([alvo])
    assert alvo in ignorados, (
        "o `check-ignore` não devolveu um caminho que o `.gitignore` cobre. Provável causa: "
        "a saída voltou CITADA (`core.quotepath`), e a comparação por string falhou calada.")
    assert _inalcancavel(alvo, ignorados)


def test_nenhuma_pagina_linka_pra_fora_do_git():
    """Um link que só abre na máquina de quem escreveu é pior que nenhum link."""
    achados = _links(_paginas())
    ignorados = _ignorados([a for a, *_ in achados])
    mortos = [f"{rel}:{ln} [{rot}] -> {d}"
              for alvo, rel, ln, rot, d in achados if _inalcancavel(alvo, ignorados)]
    assert not mortos, (
        f"{len(mortos)} link(s) apontando pra caminho que nao chega em quem clona.\n"
        f"Conserto: cite a TEORIA (docs/theory, ADR, CHANGELOG, labs clean/), que e' "
        f"versionada, ou traga o numero pro texto e deixe a mencao sem link.\n  "
        + "\n  ".join(mortos[:25]))


def test_a_exclusao_dos_adr_e_deliberada_e_tem_tamanho_conhecido():
    """Os ADRs ficam fora do gate, e o teste diz QUANTO isso esconde.

    Sem este número a exclusão vira tapete: alguém acrescenta um ADR com dez links mortos e
    ninguém percebe. Se a conta subir, foi um ADR recente que a trouxe, e o conserto é nele,
    não neste teto.
    """
    achados = _links(sorted((RAIZ / "docs" / "adr").glob("*.md")))
    ignorados = _ignorados([a for a, *_ in achados])
    # O `CLAUDE.md` saiu do repo de proposito (o `AGENTS.md` e' lido direto), e o ADR-0012, que
    # nao se edita, ainda o linka. A excecao e' nominal para o teto seguir medindo ADR novo.
    removidos = {"CLAUDE.md"}
    mortos = sum(1 for alvo, *_ in achados
                 if alvo not in removidos and _inalcancavel(alvo, ignorados))
    TETO = 67          # MEDIDO em 2026-09-01, não estimado. Catraca: só desce.
    assert mortos <= TETO, (
        f"os ADRs acumularam {mortos} links mortos, e o teto medido e' {TETO}. ADR aceito nao "
        f"se edita, entao a saida nao e' consertar os antigos: e' o ADR NOVO nao nascer com "
        f"link pra fora do git.")
