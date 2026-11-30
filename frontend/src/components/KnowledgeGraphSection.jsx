import { useMemo, useState } from "react";
import {
  Building2,
  Calendar,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileText,
  Globe,
  Network,
  Quote,
  RotateCcw,
  Scale,
  User,
  ZoomIn,
  ZoomOut,
} from "lucide-react";

const TYPE_META = {
  source: {
    label: "Source",
    plural: "Sources",
    icon: Globe,
    fillLight: "#EFF6FF",
    strokeLight: "#3B82F6",
    pill: "bg-blue-100 text-blue-800 dark:bg-blue-900/60 dark:text-blue-300",
    dot: "bg-blue-500",
  },
  fact: {
    label: "Fact",
    plural: "Facts",
    icon: FileText,
    fillLight: "#F5F3FF",
    strokeLight: "#8B5CF6",
    pill: "bg-violet-100 text-violet-800 dark:bg-violet-900/60 dark:text-violet-300",
    dot: "bg-violet-500",
  },
  claim: {
    label: "Claim",
    plural: "Claims",
    icon: Scale,
    fillLight: "#EEF2FF",
    strokeLight: "#6366F1",
    pill: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900/60 dark:text-indigo-300",
    dot: "bg-indigo-500",
  },
  organization: {
    label: "Organization",
    plural: "Organizations",
    icon: Building2,
    fillLight: "#ECFEFF",
    strokeLight: "#06B6D4",
    pill: "bg-cyan-100 text-cyan-800 dark:bg-cyan-900/60 dark:text-cyan-300",
    dot: "bg-cyan-500",
  },
  person: {
    label: "Person",
    plural: "People",
    icon: User,
    fillLight: "#FDF4FF",
    strokeLight: "#D946EF",
    pill: "bg-fuchsia-100 text-fuchsia-800 dark:bg-fuchsia-900/60 dark:text-fuchsia-300",
    dot: "bg-fuchsia-500",
  },
  date: {
    label: "Date",
    plural: "Dates",
    icon: Calendar,
    fillLight: "#F0FDF4",
    strokeLight: "#14B8A6",
    pill: "bg-teal-100 text-teal-800 dark:bg-teal-900/60 dark:text-teal-300",
    dot: "bg-teal-500",
  },
};

function getColumnBucket(nodeType) {
  if (nodeType === "source") return 0;
  if (nodeType === "fact") return 1;
  if (nodeType === "claim") return 2;
  return 3; // organization, person, date
}

function getEdgeColor(relation) {
  if (relation === "supports") return "#10B981";
  if (relation === "contradicts") return "#F43F5E";
  if (relation === "dated_on") return "#14B8A6";
  if (relation === "mentions") return "#06B6D4";
  return "#6366F1";
}

function getNodeStroke(node) {
  if (node.node_type === "claim") {
    if (node.classification === "agreement") return "#10B981";
    if (node.classification === "contradiction") return "#F43F5E";
    if (node.classification === "uncertain") return "#F59E0B";
    return "#6366F1";
  }
  return (TYPE_META[node.node_type] || TYPE_META.fact).strokeLight;
}

function computeLayout(visibleNodes) {
  const columns = [[], [], [], []];
  for (const node of visibleNodes) {
    columns[getColumnBucket(node.node_type)].push(node);
  }

  const nonEmptyCols = columns.filter((col) => col.length > 0);
  const colCount = Math.max(1, nonEmptyCols.length);
  const nodeWidth = 196;
  const nodeHeight = 52;
  const xGap = 250;
  const yGap = 72;
  const padX = 28;
  const padY = 36;

  const maxRows = Math.max(1, ...nonEmptyCols.map((c) => c.length));
  const width = Math.max(720, padX * 2 + (colCount - 1) * xGap + nodeWidth);
  const height = Math.max(260, padY * 2 + maxRows * yGap);

  const positions = {};
  nonEmptyCols.forEach((colNodes, colIdx) => {
    const totalColHeight = colNodes.length * yGap;
    const startY = Math.max(padY, (height - totalColHeight) / 2 + 8);
    const x = padX + colIdx * xGap;

    colNodes.forEach((node, rowIdx) => {
      positions[node.id] = {
        x,
        y: startY + rowIdx * yGap,
        w: nodeWidth,
        h: nodeHeight,
      };
    });
  });

  return { positions, width, height };
}

export default function KnowledgeGraphSection({ task }) {
  const graph = task?.knowledge_graph;
  const [collapsed, setCollapsed] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [hiddenTypes, setHiddenTypes] = useState({});

  const visibleNodes = useMemo(() => {
    if (!graph?.nodes) return [];
    return graph.nodes.filter((n) => !hiddenTypes[n.node_type]);
  }, [graph?.nodes, hiddenTypes]);

  const visibleNodeSet = useMemo(
    () => new Set(visibleNodes.map((n) => n.id)),
    [visibleNodes]
  );

  const visibleEdges = useMemo(() => {
    if (!graph?.edges) return [];
    return graph.edges.filter(
      (e) => visibleNodeSet.has(e.source) && visibleNodeSet.has(e.target)
    );
  }, [graph?.edges, visibleNodeSet]);

  const { positions, width, height } = useMemo(
    () => computeLayout(visibleNodes),
    [visibleNodes]
  );

  const activeNode = useMemo(() => {
    if (!graph?.nodes?.length) return null;
    return (
      visibleNodes.find((n) => n.id === selectedNodeId) ||
      visibleNodes.find((n) => n.node_type === "claim") ||
      visibleNodes[0] ||
      null
    );
  }, [graph?.nodes, visibleNodes, selectedNodeId]);

  const connectedNodeIds = useMemo(() => {
    if (!activeNode) return new Set();
    const set = new Set([activeNode.id]);
    for (const edge of visibleEdges) {
      if (edge.source === activeNode.id) set.add(edge.target);
      if (edge.target === activeNode.id) set.add(edge.source);
    }
    return set;
  }, [activeNode, visibleEdges]);

  const linkedEvidence = useMemo(() => {
    if (!activeNode || !task?.evidence?.length) return [];
    const eidSet = new Set(activeNode.evidence_ids || []);
    return task.evidence.filter((ev) => eidSet.has(ev.evidence_id));
  }, [activeNode, task?.evidence]);

  const activeRelations = useMemo(() => {
    if (!activeNode) return [];
    const nodeMap = Object.fromEntries((graph?.nodes || []).map((n) => [n.id, n]));
    return visibleEdges
      .filter((e) => e.source === activeNode.id || e.target === activeNode.id)
      .map((e) => ({
        id: e.id,
        relation: e.relation,
        direction: e.source === activeNode.id ? "outgoing" : "incoming",
        other: nodeMap[e.source === activeNode.id ? e.target : e.source],
      }))
      .filter((item) => Boolean(item.other));
  }, [activeNode, visibleEdges, graph?.nodes]);

  if (!graph || graph.nodes.length === 0) return null;

  const toggleType = (typeKey) => {
    setHiddenTypes((prev) => ({ ...prev, [typeKey]: !prev[typeKey] }));
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3.5 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <Network className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Research Knowledge Graph
            </h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Visualizes verified relationships across sources, facts, claims, organizations,
              people, and dates. Click any node to inspect links and quotes.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
            {graph.nodes.length} nodes · {graph.edges.length} links
          </span>
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            {collapsed ? (
              <>
                Show graph <ChevronDown className="h-3.5 w-3.5" />
              </>
            ) : (
              <>
                Hide graph <ChevronUp className="h-3.5 w-3.5" />
              </>
            )}
          </button>
        </div>
      </div>

      {!collapsed && (
        <div className="mt-4 space-y-4">
          {graph.note && (
            <p className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-300">
              {graph.note}
            </p>
          )}

          {/* Filter pills & zoom controls */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(TYPE_META).map(([key, meta]) => {
                const count = graph.node_counts?.[key] || 0;
                if (count === 0) return null;
                const isHidden = Boolean(hiddenTypes[key]);
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => toggleType(key)}
                    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                      isHidden
                        ? "border-slate-200 bg-slate-50 text-slate-400 opacity-60 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-500"
                        : "border-slate-200 bg-white text-slate-700 shadow-sm dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                    }`}
                  >
                    <span className={`h-2 w-2 rounded-full ${meta.dot}`} />
                    {meta.plural} ({count})
                  </button>
                );
              })}
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(0.65, Number((z - 0.15).toFixed(2))))}
                aria-label="Zoom out graph"
                className="rounded-lg border border-slate-200 bg-slate-50 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                <ZoomOut className="h-3.5 w-3.5" />
              </button>
              <span className="min-w-[42px] text-center text-[11px] font-medium text-slate-500 dark:text-slate-400">
                {Math.round(zoom * 100)}%
              </span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))}
                aria-label="Zoom in graph"
                className="rounded-lg border border-slate-200 bg-slate-50 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                <ZoomIn className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => {
                  setZoom(1);
                  setHiddenTypes({});
                }}
                aria-label="Reset graph view"
                className="rounded-lg border border-slate-200 bg-slate-50 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          {/* Interactive SVG Graph Canvas */}
          <div className="overflow-auto rounded-xl border border-slate-200 bg-slate-50/70 p-2 dark:border-slate-800 dark:bg-slate-950/70">
            <svg
              width={Math.round(width * zoom)}
              height={Math.round(height * zoom)}
              viewBox={`0 0 ${width} ${height}`}
              className="mx-auto block select-none"
            >
              {/* Edges */}
              {visibleEdges.map((edge) => {
                const srcPos = positions[edge.source];
                const dstPos = positions[edge.target];
                if (!srcPos || !dstPos) return null;

                const isHighlighted =
                  activeNode &&
                  (edge.source === activeNode.id || edge.target === activeNode.id);
                const x1 = srcPos.x + srcPos.w;
                const y1 = srcPos.y + srcPos.h / 2;
                const x2 = dstPos.x;
                const y2 = dstPos.y + dstPos.h / 2;
                const midX = (x1 + x2) / 2;
                const color = getEdgeColor(edge.relation);

                return (
                  <g key={edge.id}>
                    <path
                      d={`M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`}
                      fill="none"
                      stroke={color}
                      strokeWidth={isHighlighted ? 2.4 : 1.4}
                      strokeDasharray={edge.relation === "contradicts" ? "5 4" : undefined}
                      strokeOpacity={activeNode ? (isHighlighted ? 0.95 : 0.22) : 0.55}
                    />
                    {isHighlighted && (
                      <text
                        x={midX}
                        y={(y1 + y2) / 2 - 4}
                        textAnchor="middle"
                        fontSize="10"
                        fontWeight="600"
                        fill={color}
                      >
                        {edge.relation}
                      </text>
                    )}
                  </g>
                );
              })}

              {/* Nodes */}
              {visibleNodes.map((node) => {
                const pos = positions[node.id];
                if (!pos) return null;

                const isSelected = activeNode?.id === node.id;
                const isConnected = connectedNodeIds.has(node.id);
                const stroke = getNodeStroke(node);
                const meta = TYPE_META[node.node_type] || TYPE_META.fact;

                return (
                  <g
                    key={node.id}
                    transform={`translate(${pos.x}, ${pos.y})`}
                    onClick={() => setSelectedNodeId(node.id)}
                    className="cursor-pointer"
                    opacity={activeNode ? (isConnected ? 1 : 0.4) : 1}
                  >
                    <rect
                      width={pos.w}
                      height={pos.h}
                      rx="10"
                      className="fill-white dark:fill-slate-900"
                      stroke={stroke}
                      strokeWidth={isSelected ? 2.6 : 1.4}
                    />
                    <text
                      x="10"
                      y="17"
                      fontSize="9.5"
                      fontWeight="700"
                      fill={stroke}
                    >
                      {meta.label.toUpperCase()}
                      {node.classification ? ` · ${node.classification.toUpperCase()}` : ""}
                    </text>
                    <text
                      x="10"
                      y="35"
                      fontSize="11"
                      fontWeight="600"
                      className="fill-slate-800 dark:fill-slate-100"
                    >
                      {node.label.length > 26 ? `${node.label.slice(0, 26)}…` : node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {/* Edge legend */}
          <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 bg-emerald-500" /> supports
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 border-t-2 border-dashed border-rose-500" /> contradicts
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 bg-indigo-500" /> contains fact / relates
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 bg-cyan-500" /> mentions / dated_on
            </span>
          </div>

          {/* Selected Node Inspector */}
          {activeNode && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-slate-950/60">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      (TYPE_META[activeNode.node_type] || TYPE_META.fact).pill
                    }`}
                  >
                    {(TYPE_META[activeNode.node_type] || TYPE_META.fact).label}
                  </span>
                  {activeNode.classification && (
                    <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[11px] font-medium capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {activeNode.classification}
                    </span>
                  )}
                </div>

                {activeNode.url && (
                  <a
                    href={activeNode.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    Open Source <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>

              <p className="text-sm font-semibold text-slate-900 dark:text-white">
                {activeNode.subtitle || activeNode.label}
              </p>

              {activeRelations.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
                  {activeRelations.map((rel) => (
                    <button
                      key={rel.id}
                      type="button"
                      onClick={() => setSelectedNodeId(rel.other.id)}
                      className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-slate-700 transition hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                    >
                      <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                        {rel.relation}
                      </span>{" "}
                      → {rel.other.label}
                    </button>
                  ))}
                </div>
              )}

              {linkedEvidence.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-slate-200/80 pt-3 dark:border-slate-800">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                    Linked Verified Quotations
                  </p>
                  {linkedEvidence.map((ev) => (
                    <div
                      key={ev.evidence_id}
                      className="flex items-start gap-2 rounded-lg border border-slate-200 bg-white p-2.5 text-xs dark:border-slate-800 dark:bg-slate-900"
                    >
                      <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <div className="min-w-0 flex-1">
                        <p className="italic text-slate-700 dark:text-slate-300">"{ev.quote}"</p>
                        <a
                          href={ev.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          {ev.page_title || ev.source_url}
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
