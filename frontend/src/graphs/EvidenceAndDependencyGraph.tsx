import React, { useMemo, useState } from 'react';
import ReactFlow, { Background, Controls, Edge, MiniMap, Node } from 'reactflow';
import 'reactflow/dist/style.css';
import { InvestigationDetail } from '../types';

interface Props {
  investigation: InvestigationDetail;
  mode: 'evidence' | 'dependency';
}

export const EvidenceAndDependencyGraph: React.FC<Props> = ({ investigation, mode }) => {
  const [selectedInfo, setSelectedInfo] = useState<string>('Click any node in the graph to inspect its evidence, status, or centrality.');

  const { nodes, edges } = useMemo(() => {
    if (mode === 'dependency') {
      const graph = investigation.session?.blast_radius?.graph;
      const gNodes = graph?.nodes || [];
      const gEdges = graph?.edges || [];

      const rfNodes: Node[] = gNodes.map((n, idx) => {
        const bg =
          n.status === 'origin'
            ? '#7f1d1d'
            : n.status === 'direct'
            ? '#78350f'
            : n.status === 'indirect'
            ? '#312e81'
            : '#0f172a';
        const border =
          n.status === 'origin'
            ? '#f43f5e'
            : n.status === 'direct'
            ? '#f59e0b'
            : n.status === 'indirect'
            ? '#6366f1'
            : '#334155';
        return {
          id: n.id,
          position: { x: 80 + (idx % 3) * 230, y: 50 + Math.floor(idx / 3) * 120 },
          data: {
            label: `${n.label}\n(${n.status.toUpperCase()})`,
            details: `Component: ${n.label} | Status: ${n.status} | Centrality: ${n.centrality}`,
          },
          style: {
            background: bg,
            color: '#f8fafc',
            border: `2px solid ${border}`,
            borderRadius: '10px',
            fontSize: '11px',
            padding: '8px 12px',
            whiteSpace: 'pre-line',
            textAlign: 'center',
          },
        };
      });

      const rfEdges: Edge[] = gEdges.map((e, i) => ({
        id: `e-${i}`,
        source: e.source,
        target: e.target,
        label: e.relationship,
        animated: true,
        style: { stroke: '#38bdf8' },
        labelStyle: { fill: '#94a3b8', fontSize: 10 },
      }));
      return { nodes: rfNodes, edges: rfEdges };
    }

    // Evidence Graph: Root Cause -> Hypotheses -> Evidence -> Components
    const rfNodes: Node[] = [];
    const rfEdges: Edge[] = [];
    const topCause = investigation.hypotheses?.[0];
    if (topCause) {
      rfNodes.push({
        id: 'rc-top',
        position: { x: 260, y: 20 },
        data: {
          label: `Root Cause #1\n${topCause.cause_name.slice(0, 38)}`,
          details: `${topCause.cause_name} (Score: ${topCause.score}) — ${topCause.explanation}`,
        },
        style: {
          background: '#083344',
          color: '#ecfeff',
          border: '2px solid #06b6d4',
          borderRadius: '10px',
          fontSize: '11px',
          padding: '10px',
          width: 240,
          whiteSpace: 'pre-line',
        },
      });
    }

    const evList = (investigation.evidence || []).slice(0, 8);
    evList.forEach((ev, idx) => {
      const id = `ev-${ev.id}`;
      rfNodes.push({
        id,
        position: { x: 30 + (idx % 4) * 195, y: 150 + Math.floor(idx / 4) * 115 },
        data: {
          label: `[${ev.evidence_code}] ${ev.source_type.toUpperCase()}\n${ev.component}`,
          details: `${ev.summary} (Reliability: ${Math.round(ev.reliability_score * 100)}%)`,
        },
        style: {
          background: ev.source_type === 'log' ? '#1e1b4b' : '#0f172a',
          color: '#e2e8f0',
          border: '1px solid #475569',
          borderRadius: '8px',
          fontSize: '10px',
          padding: '8px',
          width: 175,
          whiteSpace: 'pre-line',
        },
      });
      if (topCause) {
        rfEdges.push({
          id: `rc-ev-${idx}`,
          source: 'rc-top',
          target: id,
          animated: true,
          style: { stroke: '#6366f1' },
        });
      }
    });

    return { nodes: rfNodes, edges: rfEdges };
  }, [investigation, mode]);

  return (
    <div className="space-y-3">
      <div className="h-[380px] rounded-xl overflow-hidden border border-navy-700 bg-navy-950">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          onNodeClick={(_, node) => setSelectedInfo(node.data?.details || String(node.data?.label))}
        >
          <Background color="#1e2d52" gap={18} />
          <MiniMap
            nodeColor="#06b6d4"
            maskColor="rgba(6, 11, 24, 0.75)"
            style={{ backgroundColor: '#0a1124', border: '1px solid #1e2d52' }}
          />
          <Controls />
        </ReactFlow>
      </div>
      <div className="p-3 rounded-lg bg-navy-900/90 border border-cyan-500/20 text-xs text-cyan-200">
        <span className="font-semibold text-cyan-400 mr-2">Node Inspector:</span>
        {selectedInfo}
      </div>
    </div>
  );
};
