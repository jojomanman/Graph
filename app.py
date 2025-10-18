# app.py
import dash
from dash import html, dcc, Input, Output, State, no_update
import dash_cytoscape as cyto
import dash_bootstrap_components as dbc
import pandas as pd
import base64
import io

# Import the refactored core and new persistence layer
from core import Node, Graph
from persistence import PersistenceLayer

# --- Main GUI Class ---
class GraphGUI:
    def __init__(self):
        self.persistence = PersistenceLayer() # Uses SQLite now
        self.graph = self.persistence.load_graph()

        # If the loaded graph is empty, create a sample
        if not self.graph.nodes:
            print("No existing graph found, creating a sample.")
            node_a = Node(name="Input Signal", mu_bias=1.0)
            node_b = Node(name="Integrator", op="+")
            self.graph.add_node(node_a)
            self.graph.add_node(node_b)
            self.graph.add_edge(node_a.id, node_b.id, 'A') # Uses the new add_edge method
            self.persistence.save_graph(self.graph)

        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
        self.setup_layout()
        self.setup_callbacks()

    def create_cytoscape_elements(self):
        """Generates Cytoscape elements from the new graph structure."""
        elements = []
        # Add nodes
        for node_id, node in self.graph.nodes.items():
            elements.append({
                'data': {'id': node_id, 'label': f"{node.name}\nμ={node.mu:.2f}, σ²={node.sigma2:.2f}"},
                'classes': 'observation' if node.type == "Observation" else 'latent'
            })
            # Add edges originating from this node's inputs
            if node.input_A_id:
                elements.append({'data': {'source': node.input_A_id, 'target': node_id, 'label': 'Input A'}})
            if node.input_B_id:
                elements.append({'data': {'source': node.input_B_id, 'target': node_id, 'label': 'Input B'}})
        return elements

    def setup_layout(self):
        stylesheet = [
            {'selector': 'node', 'style': {'label': 'data(label)', 'text-wrap': 'wrap', 'text-valign': 'center', 'font-size': '12px'}},
            {'selector': '.latent', 'style': {'background-color': '#A6E1FA', 'shape': 'ellipse'}},
            {'selector': '.observation', 'style': {'background-color': '#90EE90', 'shape': 'rectangle'}},
            {'selector': 'edge', 'style': {'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'label': 'data(label)', 'font-size': '12px'}},
            {'selector': ':selected', 'style': {'border-width': 3, 'border-color': '#DAA520'}}
        ]

        self.app.layout = dbc.Container([
            dcc.Interval(id='simulation-interval', interval=100, n_intervals=0, disabled=True),
            html.H1("Interactive Stochastic Graph Sandbox (SQLite Backend)"),
            dbc.Row([
                dbc.Col(
                    dbc.Card(dbc.CardBody([
                        cyto.Cytoscape(
                            id='cytoscape-graph',
                            elements=self.create_cytoscape_elements(),
                            style={'width': '100%', 'height': '75vh'},
                            layout={'name': 'dagre', 'rankDir': 'LR'},
                            stylesheet=stylesheet
                        )
                    ])), width=8
                ),
                dbc.Col([
                    dbc.Card(dbc.CardBody([
                        html.H4("Simulation Controls"),
                        dbc.Button("Run", id="run-btn", color="success", className="me-1"),
                        dbc.Button("Pause", id="pause-btn", color="warning", className="me-1"),
                        dbc.Button("Step", id="step-btn", color="info", className="me-1"),
                        dbc.Button("Reset", id="reset-btn", color="danger"),
                        html.Hr(),
                        dbc.Button("Fit Parameters", id="fit-btn", color="primary", className="w-100", disabled=True),
                        dcc.Loading(html.Div(id="fit-status"))
                    ]), className="mb-3"),
                    dbc.Card(dbc.CardBody([
                        html.H4("Node Management"),
                        dbc.Button("Add New Node", id="add-node-btn", className="w-100 mb-2"),
                    ]), className="mb-3"),
                    dbc.Card(dbc.CardBody(
                        [html.H4("Node Editor"), html.Div(id='node-editor-content', children="Click a node to edit it.")],
                        style={'maxHeight': '40vh', 'overflowY': 'auto'}
                    ))
                ], width=4),
            ]),
        ], fluid=True)

    def setup_callbacks(self):
        # Callback to update the node editor when a node is clicked
        @self.app.callback(
            Output('node-editor-content', 'children'),
            Input('cytoscape-graph', 'tapNodeData')
        )
        def display_node_data(node_data):
            if not node_data: return "Click a node to edit it."
            node = self.graph.nodes[node_data['id']]
            return html.Div([
                dcc.Store(id='selected-node-id', data=node.id),
                dbc.Label("Node Name:"),
                dbc.Input(id="node-name-input", value=node.name, type="text"),
                dbc.Label("Node Type:"),
                dcc.Dropdown(id="node-type-dropdown", options=['Latent/Rate', 'Observation'], value=node.type),
                dbc.Label("Operation:"),
                dcc.Dropdown(id="node-op-dropdown", options=['+', '*'], value=node.op),
                dbc.Label("k (Scaling Factor):", className="mt-2"),
                dbc.Input(id="node-k-input", value=node.k, type="number"),
                dbc.Label("μ_bias (Additive Bias):"),
                dbc.Input(id="node-mu-bias-input", value=node.mu_bias, type="number"),
                dbc.Label("σ²_noise (Noise Variance):"),
                dbc.Input(id="node-sigma2-noise-input", value=node.sigma2_noise, type="number", min=0, step=0.001),
                dbc.Button("Update Node", id="update-node-btn", color="success", className="w-100 mt-3"),
                dbc.Button("Delete Node", id="delete-node-btn", color="danger", className="w-100 mt-2"),
            ])

        # Combined callback for all actions that modify the graph
        @self.app.callback(
            Output('cytoscape-graph', 'elements'),
            Output('simulation-interval', 'disabled'),
            Input('add-node-btn', 'n_clicks'),
            Input('update-node-btn', 'n_clicks'),
            Input('delete-node-btn', 'n_clicks'),
            Input('run-btn', 'n_clicks'),
            Input('pause-btn', 'n_clicks'),
            Input('step-btn', 'n_clicks'),
            Input('reset-btn', 'n_clicks'),
            Input('simulation-interval', 'n_intervals'),
            State('selected-node-id', 'data'),
            [State('node-name-input', 'value'), State('node-type-dropdown', 'value'),
             State('node-op-dropdown', 'value'), State('node-k-input', 'value'),
             State('node-mu-bias-input', 'value'), State('node-sigma2-noise-input', 'value')],
            State('simulation-interval', 'disabled'),
            prevent_initial_call=True
        )
        def handle_graph_updates(add_clicks, update_clicks, delete_clicks, run_clicks, pause_clicks,
                                 step_clicks, reset_clicks, n_intervals, node_id, node_props, sim_disabled):
            ctx = dash.callback_context
            triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
            
            if triggered_id == 'run-btn': return no_update, False
            if triggered_id == 'pause-btn': return no_update, True
            
            if triggered_id == 'simulation-interval' and not sim_disabled:
                self.graph.solve_step(dt=0.01)
                return self.create_cytoscape_elements(), no_update

            if triggered_id == 'step-btn': self.graph.solve_step(dt=0.01)
            if triggered_id == 'add-node-btn': self.graph.add_node(Node())
            
            if triggered_id == 'update-node-btn' and node_id:
                node = self.graph.nodes[node_id]
                node.name, node.type, node.op = node_props[0], node_props[1], node_props[2]
                node.k, node.mu_bias, node.sigma2_noise = map(float, node_props[3:])
            
            if triggered_id == 'delete-node-btn' and node_id: self.graph.remove_node(node_id)
            
            if triggered_id == 'reset-btn':
                for node in self.graph.nodes.values():
                    node.mu, node.sigma2 = 0.0, 0.0
            
            self.persistence.save_graph(self.graph)
            return self.create_cytoscape_elements(), sim_disabled

        # Callback for creating edges
        @self.app.callback(
            Output('cytoscape-graph', 'elements', allow_duplicate=True),
            Input('cytoscape-graph', 'tapNodeData'),
            State('cytoscape-graph', 'selectedNodeData'),
            prevent_initial_call=True
        )
        def create_edge(tapped_node, selected_nodes):
            if not selected_nodes: return no_update

            source_id, target_id = selected_nodes[0]['id'], tapped_node['id']
            if source_id == target_id: return no_update
            
            target_node = self.graph.nodes[target_id]
            slot = 'A' if not target_node.input_A_id else 'B'
            
            self.graph.add_edge(source_id, target_id, slot)
            self.persistence.save_graph(self.graph)
            return self.create_cytoscape_elements()

    def run(self):
        self.app.run_server(debug=True)

# --- Entry Point ---
if __name__ == "__main__":
    gui = GraphGUI()
    gui.run()