# persistence.py
import sqlite3
from core import Graph, Node

class PersistenceLayer:
    def __init__(self, db_path: str = "graph.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Initializes the database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create the nodes table with all necessary fields, including the name
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                name TEXT,
                type TEXT,
                op TEXT,
                k REAL,
                mu_bias REAL,
                sigma2_noise REAL,
                input_A_id TEXT,
                input_B_id TEXT,
                mu REAL,
                sigma2 REAL
            )
        ''')

        conn.commit()
        conn.close()

    def save_graph(self, graph: Graph):
        """Saves the entire graph state to the SQLite database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Clear existing data to ensure a fresh save
        cursor.execute('DELETE FROM nodes')

        # Insert nodes
        for node in graph.nodes.values():
            cursor.execute('''
                INSERT INTO nodes (id, name, type, op, k, mu_bias, sigma2_noise, input_A_id, input_B_id, mu, sigma2)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (node.id, node.name, node.type, node.op, node.k, node.mu_bias,
                  node.sigma2_noise, node.input_A_id, node.input_B_id, node.mu, node.sigma2))

        conn.commit()
        conn.close()

    def load_graph(self) -> Graph:
        """Loads the graph state from the SQLite database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        graph = Graph()

        # Load nodes
        try:
            cursor.execute('SELECT id, name, type, op, k, mu_bias, sigma2_noise, input_A_id, input_B_id, mu, sigma2 FROM nodes')
            for row in cursor.fetchall():
                node = Node(
                    node_id=row[0], name=row[1], node_type=row[2], op=row[3],
                    k=row[4], mu_bias=row[5], sigma2_noise=row[6],
                    mu=row[9], sigma2=row[10]
                )
                # Set input IDs after creation
                node.input_A_id = row[7]
                node.input_B_id = row[8]
                graph.add_node(node)
        except sqlite3.OperationalError:
            # This can happen if the schema is old. Re-initializing is a safe bet.
            print("Database schema might be outdated. Re-initializing.")
            self.init_db()
            return Graph() # Return an empty graph

        conn.close()
        return graph