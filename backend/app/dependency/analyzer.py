from typing import Any, Dict, List
import networkx as nx
from app.domains.base import DomainAdapter


def build_dependency_graph(adapter: DomainAdapter) -> nx.DiGraph:
    g = nx.DiGraph()
    for comp in adapter.components:
        g.add_node(comp)
    for edge in adapter.dependencies:
        g.add_edge(
            edge.source,
            edge.target,
            relationship=edge.relationship_type,
            criticality=edge.criticality,
        )
    return g


def analyze_dependencies_and_blast_radius(
    adapter: DomainAdapter,
    abnormal_components: List[str],
    origin_component: str,
) -> Dict[str, Any]:
    g = build_dependency_graph(adapter)
    undirected = g.to_undirected()

    directly_affected = sorted(set(abnormal_components))
    indirectly_affected: List[str] = []
    cascading_paths: List[List[str]] = []

    if origin_component in g:
        # Components reachable in directed graph (both downstream dependents and upstream callers)
        for node in g.nodes:
            if node == origin_component:
                continue
            if nx.has_path(g, origin_component, node):
                path = nx.shortest_path(g, origin_component, node)
                cascading_paths.append(path)
                if node not in directly_affected:
                    indirectly_affected.append(node)
            elif nx.has_path(g, node, origin_component):
                # Upstream caller impacted by dependency failure
                path = nx.shortest_path(g, node, origin_component)
                cascading_paths.append(path)
                if node not in directly_affected:
                    indirectly_affected.append(node)
    elif origin_component in undirected:
        for node in nx.node_connected_component(undirected, origin_component):
            if node not in directly_affected:
                indirectly_affected.append(node)

    # Criticality ranking via degree centrality
    centrality = nx.degree_centrality(g) if len(g.nodes) > 0 else {}
    critical_deps = [
        {"component": comp, "centrality": round(score, 3)}
        for comp, score in sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:4]
    ]

    total_nodes = max(1, len(g.nodes))
    impacted_ratio = len(set(directly_affected + indirectly_affected)) / total_nodes

    nodes = [
        {
            "id": n,
            "label": n,
            "status": (
                "origin"
                if n == origin_component
                else ("direct" if n in directly_affected else ("indirect" if n in indirectly_affected else "healthy"))
            ),
            "centrality": round(centrality.get(n, 0.0), 3),
        }
        for n in g.nodes
    ]
    edges = [
        {
            "source": u,
            "target": v,
            "relationship": d.get("relationship", "depends_on"),
            "criticality": d.get("criticality", 0.8),
        }
        for u, v, d in g.edges(data=True)
    ]

    return {
        "origin_component": origin_component,
        "directly_affected": directly_affected,
        "indirectly_affected": sorted(set(indirectly_affected)),
        "cascading_paths": cascading_paths[:8],
        "critical_dependencies": critical_deps,
        "blast_radius_pct": round(impacted_ratio * 100, 1),
        "estimated_operational_impact": (
            "Severe multi-service disruption"
            if impacted_ratio >= 0.6
            else ("Moderate localized degradation" if impacted_ratio >= 0.3 else "Contained single-component impact")
        ),
        "graph": {"nodes": nodes, "edges": edges},
    }
