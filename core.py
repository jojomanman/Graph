# core.py
import uuid
from typing import Dict, List, Tuple, Optional

class Node:
    def __init__(self, node_id: str = None, name: str = "Untitled Node", node_type: str = "Latent/Rate",
                 op: str = "+", k: float = 1.0, mu_bias: float = 0.0, sigma2_noise: float = 0.01,
                 mu: float = 0.0, sigma2: float = 0.0):
        self.id = node_id or str(uuid.uuid4())
        self.name = name
        self.type = node_type
        self.op = op
        self.k = k
        self.mu_bias = mu_bias
        self.sigma2_noise = sigma2_noise
        self.mu = mu
        self.sigma2 = sigma2
        # Connections are now part of the node object
        self.input_A_id: Optional[str] = None
        self.input_B_id: Optional[str] = None

    def forward_propagation(self, mu_A: float, sigma2_A: float, mu_B: float, sigma2_B: float) -> Tuple[float, float]:
        mu_op = mu_A + mu_B if self.op == "+" else mu_A * mu_B
        sigma2_propagation = (sigma2_A + sigma2_B) if self.op == "+" else (sigma2_A * mu_B**2 + sigma2_B * mu_A**2 + sigma2_A * sigma2_B)
        
        mu_i = self.k * mu_op + self.mu_bias
        sigma2_i = (sigma2_propagation * self.k**2) + self.sigma2_noise
        return mu_i, sigma2_i

class Graph:
    def __init__(self):
        self.nodes: Dict[str, Node] = {}

    def add_node(self, node: Node):
        self.nodes[node.id] = node

    def remove_node(self, node_id: str):
        if node_id in self.nodes:
            del self.nodes[node_id]
            # Must also remove any connections TO this node from others
            for node in self.nodes.values():
                if node.input_A_id == node_id:
                    node.input_A_id = None
                if node.input_B_id == node_id:
                    node.input_B_id = None

    def add_edge(self, source_id: str, target_id: str, input_slot: str):
        if target_id not in self.nodes: return
        target_node = self.nodes[target_id]
        if input_slot == "A":
            target_node.input_A_id = source_id
        elif input_slot == "B":
            target_node.input_B_id = source_id

    def topological_sort(self) -> List[str]:
        graph_adj = {node_id: [] for node_id in self.nodes}
        in_degree = {node_id: 0 for node_id in self.nodes}

        for node_id, node in self.nodes.items():
            for input_id in [node.input_A_id, node.input_B_id]:
                if input_id and input_id in self.nodes:
                    graph_adj[input_id].append(node_id)
                    in_degree[node_id] += 1
        
        queue = [node_id for node_id in self.nodes if in_degree[node_id] == 0]
        order = []
        while queue:
            u = queue.pop(0)
            order.append(u)
            for v in graph_adj.get(u, []):
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    queue.append(v)
        
        if len(order) == len(self.nodes):
            return order
        else:
            print("Warning: Cycle detected or disconnected graph. Topological sort may be incorrect.")
            return list(self.nodes.keys())

    def solve_step(self, dt: float = 0.01):
        next_states = {node_id: {'mu': node.mu, 'sigma2': node.sigma2} for node_id, node in self.nodes.items()}
        order = self.topological_sort()

        for node_id in order:
            node = self.nodes[node_id]
            mu_A, sigma2_A = (self.nodes[node.input_A_id].mu, self.nodes[node.input_A_id].sigma2) if node.input_A_id else (0.0, 0.0)
            mu_B, sigma2_B = (self.nodes[node.input_B_id].mu, self.nodes[node.input_B_id].sigma2) if node.input_B_id else (0.0, 0.0)
            
            rate_mu, rate_sigma2 = node.forward_propagation(mu_A, sigma2_A, mu_B, sigma2_B)
            next_states[node_id]['mu'] = node.mu + rate_mu * dt
            next_states[node_id]['sigma2'] = node.sigma2 + rate_sigma2 * dt
        
        for node_id, state in next_states.items():
            self.nodes[node_id].mu = state['mu']
            self.nodes[node_id].sigma2 = state['sigma2']