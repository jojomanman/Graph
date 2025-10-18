from core import Node, Graph

def test_node_forward_propagation():
    # Test addition operation
    node_add = Node(op="+", k=2.0, mu_bias=1.0, sigma2_noise=0.1)
    mu_i, sigma2_i = node_add.forward_propagation(1.0, 0.1, 2.0, 0.2)
    expected_mu = 2.0 * (1.0 + 2.0) + 1.0  # 2*(3) + 1 = 7
    expected_sigma2 = 2.0**2 * (0.1 + 0.2) + 0.1  # 4*(0.3) + 0.1 = 1.3
    assert abs(mu_i - expected_mu) < 1e-6, f"Addition mean failed: {mu_i} != {expected_mu}"
    assert abs(sigma2_i - expected_sigma2) < 1e-6, f"Addition variance failed: {sigma2_i} != {expected_sigma2}"

    # Test multiplication operation
    node_mul = Node(op="*", k=1.5, mu_bias=0.5, sigma2_noise=0.05)
    mu_i, sigma2_i = node_mul.forward_propagation(2.0, 0.1, 3.0, 0.2)
    expected_mu = 1.5 * (2.0 * 3.0) + 0.5  # 1.5*6 + 0.5 = 9.5
    expected_sigma2 = 1.5**2 * (0.1*9 + 0.2*4 + 0.1*0.2) + 0.05  # 2.25*(0.9 + 0.8 + 0.02) + 0.05 = 2.25*1.72 + 0.05 ≈ 3.87 + 0.05 = 3.92
    assert abs(mu_i - expected_mu) < 1e-6, f"Multiplication mean failed: {mu_i} != {expected_mu}"
    assert abs(sigma2_i - expected_sigma2) < 1e-6, f"Multiplication variance failed: {sigma2_i} != {expected_sigma2}"

    print("Node forward propagation tests passed!")

def test_graph():
    graph = Graph()

    # Create nodes
    node1 = Node(node_type="Latent/Rate", op="+", k=1.0, mu_bias=0.0, sigma2_noise=0.0)
    node2 = Node(node_type="Latent/Rate", op="+", k=1.0, mu_bias=0.0, sigma2_noise=0.0)
    node3 = Node(node_type="Latent/Rate", op="*", k=1.0, mu_bias=0.0, sigma2_noise=0.0)

    graph.add_node(node1)
    graph.add_node(node2)
    graph.add_node(node3)

    # Add edges
    graph.add_edge(node1.id, node3.id, "A")
    graph.add_edge(node2.id, node3.id, "B")

    # Test topological sort
    order = graph.topological_sort()
    assert node1.id in order, "Node1 not in order"
    assert node2.id in order, "Node2 not in order"
    assert node3.id in order, "Node3 not in order"
    # node1 and node2 should come before node3
    idx1 = order.index(node1.id)
    idx2 = order.index(node2.id)
    idx3 = order.index(node3.id)
    assert idx1 < idx3 and idx2 < idx3, "Topological order incorrect"

    # Test solve step
    node1.mu = 1.0
    node1.sigma2 = 0.1
    node2.mu = 2.0
    node2.sigma2 = 0.2
    node3.mu = 0.0
    node3.sigma2 = 0.0

    graph.solve_step(dt=0.1)

    # After step, node3 should have updated mu and sigma2
    expected_mu = 0.0 + (1.0 * 2.0) * 0.1  # 0 + 2*0.1 = 0.2
    expected_sigma2 = 0.0 + (0.1*4 + 0.2*1 + 0.1*0.2) * 0.1  # 0 + (0.4 + 0.2 + 0.02)*0.1 = 0.062*0.1 = 0.0062
    assert abs(node3.mu - expected_mu) < 1e-6, f"Graph solve mu failed: {node3.mu} != {expected_mu}"
    assert abs(node3.sigma2 - expected_sigma2) < 1e-6, f"Graph solve sigma2 failed: {node3.sigma2} != {expected_sigma2}"

    print("Graph tests passed!")

if __name__ == "__main__":
    test_node_forward_propagation()
    test_graph()
    print("All tests passed!")