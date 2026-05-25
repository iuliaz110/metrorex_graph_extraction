# Metrorex Graph Extraction and Route Optimization

This project is a Python application that extracts and models the Bucharest Metrorex network as a graph and computes optimal routes between metro stations.  
The project combines image processing, graph theory and a simple interactive interface for route visualization.

## Overview

The main idea of the project is to start from a metro map image, process it, identify useful visual elements, and represent the metro network as a graph.  
Using this graph, the application can calculate routes between stations based on different criteria, such as travel distance, number of transfers or route structure.

This project was developed as an academic and technical study case for the Metrorex Bucharest transport network.

## Main Features

- Metro map image preprocessing
- Extraction of relevant visual elements from the map
- Station and route representation using graph structures
- Manual/assisted station coordinate selection
- Route computation between two selected stations
- Visualization of intermediate image processing steps
- Streamlit-based user interface
- Modular Python project structure

## Technologies Used

- **Python** – main programming language
- **Streamlit** – web interface for the application
- **NetworkX** – graph creation and route computation
- **OpenCV** – image processing and map preprocessing
- **Pillow** – image handling and visualization
- **Matplotlib** – plotting and visual debugging

## Project Structure

```text
metrorex_graph_extraction/
│
├── data/
│   ├── input/
│   │   └── harta_metro.png
│   │
│   └── output/
│       └── intermediate processing results
│
├── src/
│   ├── app.py                 # Streamlit application
│   ├── main.py                # Main processing script
│   ├── config.py              # Project configuration
│   ├── graph_data.py          # Metro graph data
│   ├── routing.py             # Route computation logic
│   ├── preprocess.py          # Image preprocessing functions
│   ├── io_utils.py            # Input/output utility functions
│   ├── pick_coords.py         # Coordinate selection utilities
│   ├── station_positions.py   # Station coordinate data
│   └── style.css              # Custom interface styling
│
├── requirements.txt
├── README.md
├── .gitignore
└── test_import.py
```

## Installation

Clone the repository:

```bash
git clone https://github.com/iuliaz110/metrorex_graph_extraction.git
cd metrorex_graph_extraction
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows:

```bash
.venv\Scripts\activate
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Running the Application

To start the Streamlit interface, run:

```bash
streamlit run src/app.py
```

After running the command, the application will open in the browser.

## Example Results

### Input Metro Map

![Metrorex Map](data/input/harta_metro.png)

### Detected Stations

![Detected Stations](data/output/12_detected_stations_full.png)

### Snapped Stations and Connections

![Snapped Stations](data/output/14_station_snap_connections_full.png)

## How It Works

The project follows a modular processing pipeline:

1. The Metrorex map is loaded from the input folder.
2. Image preprocessing is applied to isolate relevant visual components.
3. Different color masks and skeletonization steps are used to detect metro lines.
4. Stations and connections are represented using graph-based structures.
5. The routing module computes possible routes between selected stations.
6. The Streamlit interface displays the result in a more accessible way.

## Future Improvements

Possible future improvements include:

- Integration with live transport data or public APIs
- More accurate automatic station detection
- Interactive map visualization
- Support for real-time updates
- Improved route ranking based on estimated travel time
- Better handling of transfers between metro lines

## Academic Context

This project was created as an academic application focused on graph extraction, image processing and route optimization in public transport networks.

## Author

**Zidaru Iulia-Elena**
