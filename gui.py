import dash
from dash import html, dcc, Input, Output, State, no_update
import dash_cytoscape as cyto
import dash_bootstrap_components as dbc
import pandas as pd
import base64
import io
import json

# Placeholder for your backend classes.
# You would import your actual core, persistence, and solver classes here.
from core import Node, Graph
from persistence import PersistenceLayer

# --- Main GUI Class ---
class GraphGUI:
    def __init__(self):
        self.graph = Graph()
        self.persistence = PersistenceLayer()

        # Load existing graph or create a default one for demonstration
        try:
            self.graph = self.persistence.load_graph()
            if not self.graph.nodes: # If the loaded graph is empty, create a sample
                raise FileNotFoundError
        except (FileNotFoundError, json.JSONDecodeError):
            print("No existing graph found or graph is empty, creating a sample.")
            # Create a sample graph for initial visualization
            node_a = Node(name="Input A", mu_bias=1.0)
            node_b = Node(name="Rate B", op="+")
            node_c = Node(name="Observation C", is_observation=True, op="+")
            self.graph.add_node(node_a)
            self.graph.add_node(node_b)
            self.graph.add_node(node_c)
            self.graph.add_edge(node_a.id, node_b.id, 'A')
            self.graph.add_edge(node_a.id, node_c.id, 'A')
            self.graph.add_edge(node_b.id, node_c.id, 'B')
            self.persistence.save_graph(self.graph)


        # Initialize Dash App with Bootstrap CSS
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
        self.setup_layout()
        self.setup_callbacks()

    def create_cytoscape_elements(self):
        """Converts the internal graph representation to a Cytoscape-compatible format."""
        elements = []
        # Add Nodes
        for node_id, node in self.graph.nodes.items():
            elements.append({
                'data': {
                    'id': node_id,
                    'label': f"{node.name}\nμ={node.mu:.2f}, σ²={node.sigma2:.2f}"
                },
                'classes': 'observation' if node.is_observation else 'latent'
            })
        # Add Edges
        for i, (source, target, slot) in enumerate(self.graph.edges):
            # The edge_op needs to be stored in your graph model
            edge_op = self.graph.get_edge_op(source, target) # Assumes this method exists
            elements.append({
                'data': {
                    'id': f'{source}-{target}-{i}',
                    'source': source,
                    'target': target,
                    'label': f"Input {slot} ({edge_op})"
                }
            })
        return elements

    def setup_layout(self):
        """Defines the layout of the Dash application."""
        # Define the visual style for the Cytoscape graph
        stylesheet = [
            {'selector': 'node', 'style': {'label': 'data(label)', 'text-wrap': 'wrap', 'text-valign': 'center'}},
            {'selector': '.latent', 'style': {'background-color': '#A6E1FA', 'shape': 'ellipse'}},
            {'selector': '.observation', 'style': {'background-color': '#90EE90', 'shape': 'rectangle'}},
            {'selector': 'edge', 'style': {'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'label': 'data(label)'}},
            {'selector': ':selected', 'style': {'border-width': 3, 'border-color': '#DAA520'}}
        ]

        # Define the main application layout using Dash Bootstrap Components
        self.app.layout = dbc.Container([
            html.H1("Interactive Stochastic Graph Sandbox"),
            dbc.Row([
                # Left Column: Graph Canvas
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody([
                            cyto.Cytoscape(
                                id='cytoscape-graph',
                                elements=self.create_cytoscape_elements(),
                                style={'width': '100%', 'height': '75vh'},
                                layout={'name': 'cose'}, # 'cose' is a good default layout
                                stylesheet=stylesheet
                            )
                        ])
                    ),
                    width=8
                ),
                # Right Column: Controls and Editor
                dbc.Col(
                    [
                        dbc.Card(
                            dbc.CardBody([
                                html.H4("Controls"),
                                dbc.Button("Run", id="run-btn", color="success", className="me-1"),
                                dbc.Button("Pause", id="pause-btn", color="warning", className="me-1"),
                                dbc.Button("Reset", id="reset-btn", color="danger"),
                                html.Hr(),
                                dbc.Button("Fit Parameters", id="fit-btn", color="primary", className="w-100"),
                                dcc.Loading(html.Div(id="fit-status"))
                            ]),
                            className="mb-3"
                        ),
                        dbc.Card(
                            dbc.CardBody([
                                html.H4("Node/Edge Management"),
                                dbc.Button("Add New Node", id="add-node-btn", className="w-100 mb-2"),
                                # Add more controls for edges if needed
                            ]),
                             className="mb-3"
                        ),
                        dbc.Card(
                            dbc.CardBody(
                                [
                                 html.H4("Node Editor"),
                                 html.Div(id='node-editor-content', children="Click a node to edit it.")
                                ],
                                style={'height': '45vh', 'overflowY': 'auto'}
                            ),
                        )
                    ],
                    width=4
                ),
            ]),
            dbc.Row(
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody([
                             html.H4("Upload Observation Data (CSV)"),
                             dcc.Upload(
                                id='upload-data',
                                children=html.Div(['Drag and Drop or ', html.A('Select Files')]),
                                style={
                                    'width': '100%', 'height': '60px', 'lineHeight': '60px',
                                    'borderWidth': '1px', 'borderStyle': 'dashed',
                                    'borderRadius': '5px', 'textAlign': 'center', 'margin': '10px'
                                },
                                multiple=True
                            ),
                            html.Div(id='output-data-upload')
                        ])
                    ),
                    width=12
                ),
                className="mt-3"
            )
        ], fluid=True)


    def setup_callbacks(self):
        """Sets up all the application callbacks."""

        # Callback to update the node editor when a node is clicked
        @self.app.callback(
            Output('node-editor-content', 'children'),
            Input('cytoscape-graph', 'tapNodeData')
        )
        def display_node_data(node_data):
            if not node_data:
                return "Click a node to see its details."

            node_id = node_data['id']
            node = self.graph.nodes[node_id]

            editor_layout = html.Div([
                dcc.Store(id='selected-node-id', data=node_id),
                html.Strong("Node ID:"),
                html.P(node_id),
                html.Strong("Node Name:"),
                dbc.Input(id="node-name-input", value=node.name, type="text"),
                html.Hr(),
                dbc.Label("Operation Type:"),
                dcc.Dropdown(id="node-op-dropdown", options=['ADD', 'MULT'], value=node.op),
                dbc.Label("Scaling Factor (k):"),
                dbc.Input(id="node-k-input", value=node.k, type="number"),
                dbc.Label("Additive Bias (μ_bias):"),
                dbc.Input(id="node-mu-bias-input", value=node.mu_bias, type="number"),
                dbc.Label("Noise Variance (σ²_noise):"),
                dbc.Input(id="node-sigma2-noise-input", value=node.sigma2_noise, type="number", min=0),
                dbc.Checklist(
                    options=[{"label": "Is Observation Node", "value": 1}],
                    value=[1] if node.is_observation else [],
                    id="is-observation-checklist",
                ),
                html.Br(),
                dbc.Button("Update Node", id="update-node-btn", color="success", className="w-100 mt-2"),
                dbc.Button("Delete Selected Node", id="delete-node-btn", color="danger", className="w-100 mt-2"),
            ])
            return editor_layout

        # Callback to add a new node
        @self.app.callback(
            Output('cytoscape-graph', 'elements', allow_duplicate=True),
            Input('add-node-btn', 'n_clicks'),
            prevent_initial_call=True
        )
        def add_node(n_clicks):
            if n_clicks:
                new_node = Node(name="New Node")
                self.graph.add_node(new_node)
                self.persistence.save_graph(self.graph)
                return self.create_cytoscape_elements()
            return no_update

        # Callback to update or delete a node
        @self.app.callback(
            Output('cytoscape-graph', 'elements'),
            Input('update-node-btn', 'n_clicks'),
            Input('delete-node-btn', 'n_clicks'),
            State('selected-node-id', 'data'),
            State('node-name-input', 'value'),
            State('node-op-dropdown', 'value'),
            State('node-k-input', 'value'),
            State('node-mu-bias-input', 'value'),
            State('node-sigma2-noise-input', 'value'),
            State('is-observation-checklist', 'value'),
            prevent_initial_call=True
        )
        def update_or_delete_node(update_clicks, delete_clicks, node_id, name, op, k, mu_bias, sigma2, is_obs_list):
            ctx = dash.callback_context
            if not ctx.triggered or not node_id:
                return no_update

            button_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if button_id == 'update-node-btn':
                node = self.graph.nodes.get(node_id)
                if node:
                    node.name = name
                    node.op = op
                    node.k = float(k)
                    node.mu_bias = float(mu_bias)
                    node.sigma2_noise = float(sigma2)
                    node.is_observation = bool(is_obs_list)
                    print(f"Updated node {node_id} with name {name}")

            elif button_id == 'delete-node-btn':
                if node_id in self.graph.nodes:
                    self.graph.remove_node(node_id) # Assumes this method exists
                    print(f"Deleted node {node_id}")

            self.persistence.save_graph(self.graph)
            return self.create_cytoscape_elements()

        # Callback for CSV upload
        @self.app.callback(
            Output('output-data-upload', 'children'),
            Input('upload-data', 'contents'),
            State('upload-data', 'filename')
        )
        def update_output(list_of_contents, list_of_names):
            if list_of_contents is not None:
                children = []
                for content, name in zip(list_of_contents, list_of_names):
                    content_type, content_string = content.split(',')
                    decoded = base64.b64decode(content_string)
                    try:
                        if 'csv' in name:
                            # Assume the user uploaded a CSV file
                            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
                            # Here, you would process the dataframe.
                            # For example, map the filename/column to a Node_ID
                            # and store the timestamped data.
                            status = f"Successfully uploaded and processed '{name}' with {len(df)} rows."
                            children.append(html.Div(status))
                        else:
                            children.append(html.Div(f"File '{name}' is not a CSV. Please upload CSV files only."))
                    except Exception as e:
                        print(e)
                        children.append(html.Div(f"There was an error processing the file '{name}'."))
                return html.Div(children)
            return no_update

        # Placeholder callback for the 'Fit Parameters' button
        @self.app.callback(
            Output('fit-status', 'children'),
            Input('fit-btn', 'n_clicks'),
            prevent_initial_call=True
        )
        def fit_parameters(n_clicks):
            if n_clicks:
                # --- THIS IS WHERE YOU TRIGGER YOUR BACKEND SOLVER ---
                # Example:
                # optimizer = ParticleFilterOptimizer(self.graph, self.uploaded_data)
                # best_params = optimizer.run()
                # self.graph.update_parameters(best_params)
                # self.persistence.save_graph(self.graph)
                return "Parameter fitting process initiated... (backend logic not implemented)"
            return ""

    def run(self):
        """Starts the Dash server."""
        self.app.run_server(debug=True)

# --- Entry Point ---
if __name__ == "__main__":
    # You need to ensure 'core.py' and 'persistence.py' exist and are structured
    # to be compatible with this GUI's operations (e.g., graph.remove_node).
    gui = GraphGUI()
    gui.run()