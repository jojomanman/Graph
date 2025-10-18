# Graph Simulation Sandbox

A Python implementation of a minimal graph structure for mathematical computation, featuring probabilistic nodes with Gaussian distributions, dynamic flow simulation, and an interactive web-based sandbox environment.

## Features

### Computational Core
- **Node-based computation**: Each node represents a probabilistic operation with Gaussian PDFs
- **Forward propagation**: Computes mean (μ) and variance (σ²) through addition and multiplication operations
- **Dynamic flow simulation**: Time-evolution through Euler integration of rate nodes
- **Topological sorting**: Ensures correct computation order for dependent nodes

### Persistence Layer
- **SQLite database**: Stores graph structure and node parameters persistently
- **Load/Save functionality**: Full graph serialization and deserialization
- **Real-time updates**: Modify node parameters and persist changes immediately

### Interactive Environment
- **Web-based GUI**: Built with Dash and Plotly for modern web interface
- **Graph visualization**: Dynamic network visualization with NetworkX
- **Real-time simulation**: Run/pause/step controls with adjustable time steps
- **Node editing**: Modify all node parameters through intuitive controls
- **Time evolution plots**: Visualize μ and σ² over time for all nodes
- **Observation handling**: Input external data points and compute likelihoods for particle filter integration

## Installation

1. Clone or download the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Running the Sandbox
```bash
python gui.py
```

This will start a local web server. Open your browser to `http://127.0.0.1:8050/` to access the interactive environment.

### Core Components

#### Node Parameters
- `type`: "Latent/Rate" or "Observation"
- `op`: "+" (addition) or "*" (multiplication)
- `k`: Scaling factor
- `mu_bias`: Additive bias
- `sigma2_noise`: Noise variance
- `input_A_id`, `input_B_id`: Source node IDs for inputs

#### Graph Operations
- Add nodes and connect them with edges
- Modify node parameters in real-time
- Run dynamic simulations with adjustable time steps
- Visualize state evolution over time
- For observation nodes, input data and see likelihood computations

### Testing
Run the test suites to verify functionality:
```bash
python test_core.py
python test_persistence.py
```

## Mathematical Foundation

Each node computes its output PDF as:
```
μ_i = k × (μ_A ⊕ μ_B) + μ_bias
σ²_i = k² × σ²_propagation + σ²_noise
```

Where ⊕ is either addition (+) or multiplication (*), and σ²_propagation accounts for variance propagation through the operation.

The dynamic flow simulation integrates rates over time using Euler's method:
```
State(t+Δt) = State(t) + Rate(t) × Δt
```

## Architecture

- `core.py`: Node and Graph classes with mathematical computations
- `persistence.py`: SQLite-based data persistence
- `gui.py`: Dash web application with interactive controls
- `test_*.py`: Unit tests for core functionality

## Future Extensions

- Full particle filter implementation for state estimation
- Advanced graph algorithms (shortest paths, cycles detection)
- Export/import graph configurations
- Real-time collaboration features
- Performance optimizations for large graphs