from core import Node, Graph
from persistence import PersistenceLayer

def test_persistence():
    # Create a sample graph
    graph = Graph()

    node1 = Node(node_type="Latent/Rate", op="+", k=1.0, mu_bias=0.0, sigma2_noise=0.0)
    node2 = Node(node_type="Latent/Rate", op="*", k=2.0, mu_bias=1.0, sigma2_noise=0.1)
    node3 = Node(node_type="Observation", op="+", k=1.0, mu_bias=0.0, sigma2_noise=0.5)

    graph.add_node(node1)
    graph.add_node(node2)
    graph.add_node(node3)

    graph.add_edge(node1.id, node2.id, "A")
    graph.add_edge(node2.id, node3.id, "B")

    # Set some state
    node1.mu = 1.0
    node1.sigma2 = 0.1
    node2.mu = 2.0
    node2.sigma2 = 0.2
    node3.mu = 3.0
    node3.sigma2 = 0.3

    # Save graph
    persistence = PersistenceLayer("test_graph.db")
    persistence.save_graph(graph)

    # Load graph
    loaded_graph = persistence.load_graph()

    # Check nodes
    assert len(loaded_graph.nodes) == 3
    for node_id, node in loaded_graph.nodes.items():
        original_node = graph.nodes[node_id]
        assert node.id == original_node.id
        assert node.type == original_node.type
        assert node.op == original_node.op
        assert abs(node.k - original_node.k) < 1e-6
        assert abs(node.mu_bias - original_node.mu_bias) < 1e-6
        assert abs(node.sigma2_noise - original_node.sigma2_noise) < 1e-6
        assert node.mu == original_node.mu
        assert node.sigma2 == original_node.sigma2

    # Check edges
    assert len(loaded_graph.edges) == 2
    assert loaded_graph.edges == graph.edges

    # Test update node
    persistence.update_node(node1.id, "mu", 5.0)
    updated_graph = persistence.load_graph()
    assert updated_graph.nodes[node1.id].mu == 5.0

    print("Persistence tests passed!")

if __name__ == "__main__":
    test_persistence()
    print("All persistence tests passed!")