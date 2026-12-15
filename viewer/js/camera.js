/**
 * camera.js - One owner for Galaxy focus, camera flight and node illumination.
 */

const SMALL_TALK_PATTERNS = [
  /^(hello|hi|hey|good morning|good afternoon|good evening|greetings)\b/i,
  /^(who are you|what are you|tell me a joke|how are you|thank you|thanks)\b/i
];

export function isSmallTalk(text) {
  if (!text) return true;
  const cleaned = text.trim();
  return SMALL_TALK_PATTERNS.some(p => p.test(cleaned));
}

export function createFocusManager(graphInstance, openSidePanel) {
  let highlightedNodes = new Set();
  let highlightedLinks = new Set();

  function resetHighlights() {
    highlightedNodes.clear();
    highlightedLinks.clear();
    graphInstance.nodeColor(graphInstance.nodeColor()); // Trigger re-render
  }

  /**
   * Sole entry point for focusing attention on nodes.
   * Handles single source dive, cluster illumination, and small-talk suppression.
   */
  function handleAnswerFocus(userQuestion, nodesUsed) {
    if (isSmallTalk(userQuestion)) {
      // Small talk must not drag the camera around
      return;
    }

    if (!nodesUsed || nodesUsed.length === 0) {
      return;
    }

    const graphData = graphInstance.graphData();
    const nodeMap = new Map(graphData.nodes.map(n => [n.id, n]));

    if (nodesUsed.length >= 4) {
      // CLUSTER RULE: If 4 or more notes, do not fly to an arbitrary node. Light the whole cluster.
      highlightedNodes = new Set(nodesUsed);
      
      // Highlight connecting links
      highlightedLinks = new Set(
        graphData.links.filter(l => 
          nodesUsed.includes(typeof l.source === 'object' ? l.source.id : l.source) &&
          nodesUsed.includes(typeof l.target === 'object' ? l.target.id : l.target)
        )
      );

      graphInstance.nodeColor(node => highlightedNodes.has(node.id) ? '#00f0ff' : null);
      return;
    }

    // SINGLE SOURCE DIVE: Fly camera to top source node
    const topNodeId = nodesUsed[0];
    const targetNode = nodeMap.get(topNodeId);
    if (!targetNode) return;

    // Direct neighbours
    const neighbors = new Set([topNodeId]);
    graphData.links.forEach(link => {
      const s = typeof link.source === 'object' ? link.source.id : link.source;
      const t = typeof link.target === 'object' ? link.target.id : link.target;
      if (s === topNodeId) neighbors.add(t);
      if (t === topNodeId) neighbors.add(s);
    });

    highlightedNodes = neighbors;
    graphInstance.nodeColor(node => {
      if (node.id === topNodeId) return '#00f0ff'; // Primary source
      if (neighbors.has(node.id)) return '#e5b95c'; // Neighbour
      return null;
    });

    // Fly camera smoothly to top source node
    const distance = 80;
    const distRatio = 1 + distance / Math.hypot(targetNode.x || 1, targetNode.y || 1, targetNode.z || 1);
    
    graphInstance.cameraPosition(
      { 
        x: (targetNode.x || 0) * distRatio, 
        y: (targetNode.y || 0) * distRatio, 
        z: (targetNode.z || 0) * distRatio 
      },
      targetNode, // look-at
      1800 // transition ms
    );

    // Open side panel with note excerpt
    if (openSidePanel) {
      openSidePanel(targetNode);
    }
  }

  function focusSingleNode(node) {
    if (!node) return;
    const distance = 80;
    const distRatio = 1 + distance / Math.hypot(node.x || 1, node.y || 1, node.z || 1);
    
    graphInstance.cameraPosition(
      { 
        x: (node.x || 0) * distRatio, 
        y: (node.y || 0) * distRatio, 
        z: (node.z || 0) * distRatio 
      },
      node,
      1500
    );
    if (openSidePanel) {
      openSidePanel(node);
    }
  }

  return {
    handleAnswerFocus,
    focusSingleNode,
    resetHighlights
  };
}
