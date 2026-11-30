#!/usr/bin/env python
# -*- coding: utf-8 -*-

import re
import sys


def load_papers(path):
    with open(path, encoding="utf-8") as file:
        content = file.read()
    parts = re.split(r"(?m)^(?=\\item(?:\s|\[))", content.strip())
    return [part.strip() for part in parts if part.strip()]


def paper_arxiv_id(paper):
    matches = re.findall(r"\\arxiv\{([^}]+)\}", paper)
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one arXiv ID in paper entry, found {len(matches)}"
        )
    return matches[0]


def load_roles(path):
    with open(path, encoding="utf-8") as file:
        lines = file.read().splitlines()

    roles = []
    arxiv_id = None
    role_lines = []

    def finish_role():
        role = "\n".join(role_lines).strip()
        if not role:
            raise ValueError(f"No role description for arXiv:{arxiv_id}")
        roles.append((arxiv_id, role))

    for line in lines:
        match = re.match(r"^\s*%\s*arXiv:\s*(\S+)", line, re.IGNORECASE)
        if match:
            if arxiv_id is not None:
                finish_role()
            arxiv_id = match.group(1)
            role_lines = []
        elif arxiv_id is not None:
            if line.strip().startswith("%"):
                continue
            role_lines.append(line)
        elif line.strip() and not line.strip().startswith("%"):
            raise ValueError("Role description found without an arXiv ID comment")

    if arxiv_id is not None:
        finish_role()

    role_ids = [arxiv_id for arxiv_id, _ in roles]
    if len(role_ids) != len(set(role_ids)):
        raise ValueError("Duplicate arXiv ID in role descriptions")
    return roles


def pair_papers_with_roles(papers, roles):
    papers_by_id = {}
    for paper in papers:
        arxiv_id = paper_arxiv_id(paper)
        if arxiv_id in papers_by_id:
            raise ValueError(f"Duplicate paper arXiv ID: {arxiv_id}")
        papers_by_id[arxiv_id] = paper

    roles_by_id = dict(roles)
    missing_roles = papers_by_id.keys() - roles_by_id.keys()
    extra_roles = roles_by_id.keys() - papers_by_id.keys()
    if missing_roles or extra_roles:
        errors = []
        if missing_roles:
            errors.append(
                "missing roles for arXiv ID(s): " + ", ".join(sorted(missing_roles))
            )
        if extra_roles:
            errors.append(
                "roles have no matching paper for arXiv ID(s): "
                + ", ".join(sorted(extra_roles))
            )
        raise ValueError("; ".join(errors))
    return [(paper, roles_by_id[paper_arxiv_id(paper)]) for paper in papers]


def render_with_roles(papers_path, roles_path, output_path, warn_extra_roles=True):
    papers = load_papers(papers_path)
    roles = dict(load_roles(roles_path))

    papers_by_id = {}
    for paper in papers:
        arxiv_id = paper_arxiv_id(paper)
        if arxiv_id in papers_by_id:
            raise ValueError(f"Duplicate paper arXiv ID: {arxiv_id}")
        papers_by_id[arxiv_id] = paper

    missing_roles = sorted(papers_by_id.keys() - roles.keys())
    extra_roles = sorted(roles.keys() - papers_by_id.keys())
    if missing_roles:
        print(
            f"WARNING: {roles_path}: no contribution description for arXiv ID(s): "
            + ", ".join(missing_roles),
            file=sys.stderr,
        )
    if extra_roles and warn_extra_roles:
        print(
            f"WARNING: {roles_path}: contribution description has no matching "
            "publication for arXiv ID(s): "
            + ", ".join(extra_roles),
            file=sys.stderr,
        )

    blocks = []
    for arxiv_id, paper in papers_by_id.items():
        blocks.extend((paper, ""))
        role = roles.get(arxiv_id)
        if role:
            blocks.extend((r"\par{\small\textit{Contribution:} " + role + r"\par}", ""))

    with open(output_path, "w", encoding="utf-8") as file:
        file.write("\n".join(blocks).rstrip() + "\n")

    return len(papers), len(papers_by_id.keys() & roles.keys())
