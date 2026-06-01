import { useState, useMemo } from 'react';
import { ReactFlow, Controls, Background, MiniMap, BackgroundVariant } from '@xyflow/react';
import type { Node } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Network, Search } from 'lucide-react';
import { useGraph } from '../hooks/useGraph';
import { PageHeader } from '../components/PageHeader';
import { AssetNode } from '../components/AssetNode';
import dagre from 'dagre';

const nodeTypes = {
  asset: AssetNode,
};

export function Graph() {
  const [target, setTarget] = useState('scanme.nmap.org');
  const [minRisk, setMinRisk] = useState(0);
  const [searchInput, setSearchInput] = useState(target);
  
  const { data, isLoading } = useGraph(target, minRisk);

  const { nodes: layoutedNodes, edges: layoutedEdges } = useMemo(() => {
    if (!data || data.nodes.length === 0) return { nodes: [], edges: [] };
    
    let allEdges = [...data.edges];
    
    // Synthesize edges based on subdomains to create a proper hierarchical tree
    if (allEdges.length === 0) {
      const domainMap = new Map();
      data.nodes.forEach(n => {
        domainMap.set(n.data?.subdomain || n.label, n.id);
      });
      
      data.nodes.forEach(node => {
        const domain = node.data?.subdomain || node.label;
        if (!domain) return;
        
        const parts = domain.split('.');
        if (parts.length > 2) {
          const parent = parts.slice(1).join('.');
          const parentId = domainMap.get(parent);
          if (parentId && parentId !== node.id) {
            allEdges.push({ id: `${parentId}-${node.id}`, source: parentId, target: node.id, type: 'subdomain' } as any);
          } else {
             const rootId = domainMap.get(target);
             if (rootId && rootId !== node.id && domain !== target) {
               allEdges.push({ id: `${rootId}-${node.id}`, source: rootId, target: node.id, type: 'subdomain' } as any);
             }
          }
        }
      });
      
      const targetId = domainMap.get(target);
      if (targetId) {
         const connectedTargets = new Set(allEdges.map(e => e.target));
         data.nodes.forEach(node => {
            if (node.id !== targetId && !connectedTargets.has(node.id)) {
               allEdges.push({ id: `fallback-${targetId}-${node.id}`, source: targetId, target: node.id, type: 'subdomain' } as any);
            }
         });
      }
    }
    
    const dagreGraph = new dagre.graphlib.Graph();
    dagreGraph.setDefaultEdgeLabel(() => ({}));
    dagreGraph.setGraph({ rankdir: 'LR', ranksep: 200, nodesep: 50 });
    
    data.nodes.forEach(n => dagreGraph.setNode(n.id, { width: 280, height: 180 }));
    allEdges.forEach(e => dagreGraph.setEdge(e.source, e.target));
    
    dagre.layout(dagreGraph);
    
    const layoutNodes: Node[] = data.nodes.map(node => {
      const pos = dagreGraph.node(node.id);
      return {
        id: node.id,
        type: 'asset',
        position: { x: pos.x - 140, y: pos.y - 90 },
        data: node as any,
      };
    });
    
    const nodeMap = new Map(data.nodes.map(n => [n.id, n as any]));

    const layoutEdges = allEdges.map(edge => {
      const targetNode = nodeMap.get(edge.target);
      const riskScore = targetNode?.risk_score || 0;
      
      let strokeColor = 'var(--color-accent-cyan)';
      if (riskScore >= 90) strokeColor = 'var(--color-risk-critical)';
      else if (riskScore >= 70) strokeColor = 'var(--color-risk-high)';
      else if (riskScore >= 50) strokeColor = 'var(--color-risk-medium)';

      return {
        id: edge.id,
        source: edge.source,
        target: edge.target,
        label: edge.type,
        type: 'smoothstep',
        animated: true,
        style: { stroke: strokeColor, strokeWidth: riskScore >= 70 ? 2 : 1.5, opacity: riskScore >= 50 ? 0.9 : 0.4 },
        labelStyle: { fill: 'var(--color-text-secondary)', fontSize: 10, fontWeight: 500 },
        labelBgStyle: { fill: 'var(--color-surface-1)', fillOpacity: 0.9 },
      };
    });
    
    return { nodes: layoutNodes, edges: layoutEdges };
  }, [data, target]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchInput) setTarget(searchInput);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      <div className="px-6 pt-6 shrink-0">
        <PageHeader 
          title="Attack Surface Graph"
          description="Interactive visualization mapping the relationships between discovered domains, subdomains, and IP addresses."
          info="Adjust the minimum risk score to highlight critical attack paths."
        />
      </div>
      <div className="flex-1 flex flex-col md:flex-row relative bg-surface-0 overflow-hidden border-t border-border mt-2">
      
      {/* Left Control Panel */}
      <div className="w-full md:w-80 border-r border-border bg-surface-1/50 backdrop-blur-md p-4 flex flex-col z-10 shrink-0 overflow-y-auto">
        <h2 className="text-lg font-bold text-text-primary flex items-center gap-2 mb-6">
          <Network className="w-5 h-5 text-accent-violet" /> Graph Explorer
        </h2>
        
        <form onSubmit={handleSearch} className="space-y-4 mb-8">
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1">Target Domain</label>
            <input
              type="text"
              value={searchInput}
              onChange={e => setSearchInput(e.target.value)}
              className="w-full bg-surface-2 border border-border rounded-md py-1.5 px-3 text-sm text-text-primary focus:border-accent-violet focus:outline-none"
            />
          </div>
          
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1">
              Minimum Risk Score: {minRisk}
            </label>
            <input
              type="range"
              min="0" max="100" step="10"
              value={minRisk}
              onChange={e => setMinRisk(Number(e.target.value))}
              className="w-full accent-accent-violet"
            />
          </div>
          
          <button type="submit" className="btn-primary w-full py-2 mt-4 flex items-center justify-center gap-2">
            <Search className="w-4 h-4" /> Load Graph Tree
          </button>
        </form>

        <div className="mt-auto pt-4 border-t border-border">
          <h3 className="text-xs font-semibold text-text-secondary mb-2 uppercase tracking-wider">Legend</h3>
          <div className="space-y-2 text-xs text-text-muted">
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-risk-critical animate-pulse" /> Critical Risk (90+)</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-risk-high" /> High Risk (70-89)</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-risk-medium" /> Medium Risk (50-69)</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-risk-low" /> Low Risk (0-49)</div>
            <div className="flex items-center gap-2 mt-4"><span className="w-2 h-2 rounded-full bg-status-alive" /> Alive</div>
            <div className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-status-dead" /> Dead</div>
          </div>
        </div>
      </div>

      {/* Graph Canvas */}
      <div className="flex-1 h-full relative">
        {isLoading ? (
          <div className="absolute inset-0 flex items-center justify-center bg-surface-0/80 z-20">
             <div className="text-center">
               <div className="w-10 h-10 border-4 border-accent-violet border-t-transparent rounded-full animate-spin mx-auto mb-4" />
               <p className="text-text-secondary font-medium">Computing graph relationships...</p>
             </div>
          </div>
        ) : (
          <ReactFlow
            nodes={layoutedNodes}
            edges={layoutedEdges}
            nodeTypes={nodeTypes}
            fitView
            proOptions={{ hideAttribution: true }}
            className="bg-surface-0"
          >
            <Background variant={BackgroundVariant.Dots} gap={12} size={1} color="var(--color-border-hover)" />
            <Controls className="!bg-surface-2 !border-border !fill-text-secondary" />
            <MiniMap 
              className="!bg-surface-1 !border-border rounded-lg overflow-hidden" 
              nodeColor="var(--color-surface-4)" 
              maskColor="rgba(0,0,0,0.3)"
            />
          </ReactFlow>
        )}
      </div>
    </div>
  </div>
  );
}
