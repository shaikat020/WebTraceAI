from __future__ import annotations

from collections import Counter
import re
from typing import Optional
from pydantic import BaseModel, Field

from app.agent.browser import normalize_url
from app.schemas.research import (
    EvidenceAnalysisResult,
    EvidenceItem,
    GraphEdge,
    GraphNode,
    GraphNodeType,
    KnowledgeGraphResult,
)
from app.services.gemini_client import GeminiClient


ENTITY_SYSTEM_INSTRUCTION = """You extract named entities strictly from verified evidence statements and quotations.
RULES:
1. Extract ONLY organizations, people, and explicit dates/years/time-periods that literally appear in the provided verified evidence text.
2. Reference each entity ONLY by the integer evidence_indices where it appears.
3. Never invent entities, dates, people, or organizations not present in the text.
4. Keep entity labels concise and canonical (e.g., "Python Software Foundation", "2025", "Guido van Rossum")."""


class ExtractedEntity(BaseModel):
    label: str = Field(..., description="Exact entity name or date appearing in the verified evidence.")
    entity_type: GraphNodeType = Field(..., description="Must be organization, person, or date.")
    evidence_indices: list[int] = Field(default_factory=list)
    relation: str = Field(default="mentions", description="Relationship such as mentions, dated_on, or relates_to.")


class LLMEntityExtractionOutput(BaseModel):
    entities: list[ExtractedEntity] = Field(default_factory=list)


def _truncate_label(text: str, max_len: int = 72) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip() + "…"


def _entity_appears_in_evidence(label: str, items: list[EvidenceItem]) -> bool:
    needle = re.sub(r"\s+", " ", label).strip().lower()
    if len(needle) < 2:
        return False
    for item in items:
        haystack = re.sub(r"\s+", " ", f"{item.fact} {item.quote} {item.page_title}").lower()
        if needle in haystack:
            return True
    return False


class KnowledgeGraphBuilder:
    """Builds a grounded knowledge graph connecting claims, sources, facts, organizations, people, and dates."""

    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        self.gemini = gemini_client

    async def build(
        self,
        question: str,
        evidence: list[EvidenceItem],
        evidence_analysis: Optional[EvidenceAnalysisResult] = None,
    ) -> KnowledgeGraphResult:
        verified_items = [
            item
            for item in evidence
            if item.verified and item.fact.strip() and item.quote.strip() and item.source_url.strip()
        ]

        if not verified_items:
            return KnowledgeGraphResult(
                nodes=[],
                edges=[],
                node_counts={},
                note="No verified evidence was available to construct a knowledge graph.",
                failed=False,
            )

        nodes: list[GraphNode] = []
        edges: list[GraphEdge] = []
        node_by_id: dict[str, GraphNode] = {}
        edge_keys: set[tuple[str, str, str]] = set()

        def add_node(node: GraphNode) -> GraphNode:
            existing = node_by_id.get(node.id)
            if existing is not None:
                for eid in node.evidence_ids:
                    if eid and eid not in existing.evidence_ids:
                        existing.evidence_ids.append(eid)
                return existing
            node_by_id[node.id] = node
            nodes.append(node)
            return node

        def add_edge(source: str, target: str, relation: str, evidence_id: str = "") -> None:
            key = (source, target, relation)
            if key in edge_keys or source == target:
                return
            edge_keys.add(key)
            edges.append(
                GraphEdge(
                    id=f"edge-{len(edges) + 1}",
                    source=source,
                    target=target,
                    relation=relation,
                    evidence_id=evidence_id,
                )
            )

        # 1. Source nodes
        source_node_id_by_norm: dict[str, str] = {}
        for item in verified_items:
            norm = normalize_url(item.source_url)
            if norm not in source_node_id_by_norm:
                src_id = f"src-{len(source_node_id_by_norm) + 1}"
                source_node_id_by_norm[norm] = src_id
                add_node(
                    GraphNode(
                        id=src_id,
                        label=_truncate_label(item.page_title or item.source_url, 56),
                        node_type=GraphNodeType.SOURCE,
                        subtitle=item.source_url,
                        url=item.source_url,
                        evidence_ids=[item.evidence_id] if item.evidence_id else [],
                    )
                )
            else:
                src_node = node_by_id[source_node_id_by_norm[norm]]
                if item.evidence_id and item.evidence_id not in src_node.evidence_ids:
                    src_node.evidence_ids.append(item.evidence_id)

        # 2. Fact nodes linked to their verified source
        fact_node_id_by_eid: dict[str, str] = {}
        for idx, item in enumerate(verified_items):
            fact_id = f"fact-{idx + 1}"
            if item.evidence_id:
                fact_node_id_by_eid[item.evidence_id] = fact_id
            add_node(
                GraphNode(
                    id=fact_id,
                    label=_truncate_label(item.fact, 68),
                    node_type=GraphNodeType.FACT,
                    subtitle=item.fact,
                    evidence_ids=[item.evidence_id] if item.evidence_id else [],
                )
            )
            src_id = source_node_id_by_norm[normalize_url(item.source_url)]
            add_edge(src_id, fact_id, "contains_fact", item.evidence_id)

        # 3. Claim nodes from Evidence Analysis linked to Sources and Facts
        if evidence_analysis and evidence_analysis.claims:
            for idx, claim_item in enumerate(evidence_analysis.claims):
                claim_id = f"claim-{idx + 1}"
                linked_eids = [
                    ref.evidence_id
                    for ref in (
                        claim_item.supporting_sources
                        + claim_item.contradicting_sources
                        + claim_item.related_sources
                    )
                    if ref.evidence_id
                ]
                add_node(
                    GraphNode(
                        id=claim_id,
                        label=_truncate_label(claim_item.claim, 68),
                        node_type=GraphNodeType.CLAIM,
                        subtitle=claim_item.explanation,
                        evidence_ids=list(dict.fromkeys(linked_eids)),
                        classification=claim_item.classification.value,
                    )
                )

                for ref in claim_item.supporting_sources:
                    src_id = source_node_id_by_norm.get(normalize_url(ref.source_url))
                    if src_id:
                        add_edge(src_id, claim_id, "supports", ref.evidence_id)
                    if ref.evidence_id in fact_node_id_by_eid:
                        add_edge(fact_node_id_by_eid[ref.evidence_id], claim_id, "supports", ref.evidence_id)

                for ref in claim_item.contradicting_sources:
                    src_id = source_node_id_by_norm.get(normalize_url(ref.source_url))
                    if src_id:
                        add_edge(src_id, claim_id, "contradicts", ref.evidence_id)
                    if ref.evidence_id in fact_node_id_by_eid:
                        add_edge(fact_node_id_by_eid[ref.evidence_id], claim_id, "contradicts", ref.evidence_id)

                for ref in claim_item.related_sources:
                    src_id = source_node_id_by_norm.get(normalize_url(ref.source_url))
                    if src_id:
                        add_edge(src_id, claim_id, "relates_to", ref.evidence_id)
                    if ref.evidence_id in fact_node_id_by_eid:
                        add_edge(fact_node_id_by_eid[ref.evidence_id], claim_id, "relates_to", ref.evidence_id)

        # 4. Grounded entity extraction (organizations, people, dates) via Gemini
        note = ""
        failed = False
        if self.gemini is not None:
            lines = [
                f"[{idx}] Fact={item.fact} | Quote=\"{item.quote}\""
                for idx, item in enumerate(verified_items)
            ]
            prompt = (
                f"Research Question: {question}\n\n"
                "Verified Evidence:\n"
                + "\n".join(lines)
                + "\n\nExtract organizations, people, and explicit dates/years mentioned verbatim in these items."
            )
            try:
                entity_out = await self.gemini.agenerate_json(
                    prompt=prompt,
                    schema_cls=LLMEntityExtractionOutput,
                    system_instruction=ENTITY_SYSTEM_INSTRUCTION,
                    temperature=0.0,
                )
                entity_id_by_key: dict[tuple[str, str], str] = {}
                allowed_types = {
                    GraphNodeType.ORGANIZATION,
                    GraphNodeType.PERSON,
                    GraphNodeType.DATE,
                }
                for ent in entity_out.entities:
                    if ent.entity_type not in allowed_types:
                        continue
                    clean_label = re.sub(r"\s+", " ", ent.label).strip()
                    if not clean_label:
                        continue

                    valid_items = [
                        (idx, verified_items[idx])
                        for idx in ent.evidence_indices
                        if isinstance(idx, int) and 0 <= idx < len(verified_items)
                    ]
                    if not valid_items:
                        continue

                    if not _entity_appears_in_evidence(clean_label, [it for _, it in valid_items]):
                        continue

                    key = (ent.entity_type.value, clean_label.lower())
                    if key not in entity_id_by_key:
                        ent_id = f"ent-{len(entity_id_by_key) + 1}"
                        entity_id_by_key[key] = ent_id
                        add_node(
                            GraphNode(
                                id=ent_id,
                                label=_truncate_label(clean_label, 48),
                                node_type=ent.entity_type,
                                subtitle=f"{ent.entity_type.value.title()}: {clean_label}",
                                evidence_ids=[it.evidence_id for _, it in valid_items if it.evidence_id],
                            )
                        )
                    else:
                        ent_id = entity_id_by_key[key]
                        ent_node = node_by_id[ent_id]
                        for _, it in valid_items:
                            if it.evidence_id and it.evidence_id not in ent_node.evidence_ids:
                                ent_node.evidence_ids.append(it.evidence_id)

                    rel = (
                        "dated_on"
                        if ent.entity_type == GraphNodeType.DATE
                        else (ent.relation.strip() or "mentions")
                    )
                    for idx, it in valid_items:
                        fact_id = f"fact-{idx + 1}"
                        add_edge(fact_id, ent_id, rel, it.evidence_id)
            except Exception as exc:
                failed = True
                note = f"Entity extraction fallback ({type(exc).__name__}); showing source, claim, and fact relationships."

        counts = dict(Counter(n.node_type.value for n in nodes))
        return KnowledgeGraphResult(
            nodes=nodes,
            edges=edges,
            node_counts=counts,
            note=note,
            failed=failed,
        )
