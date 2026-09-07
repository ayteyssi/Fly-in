*This project has been created as part of the 42 curriculum by ayteyssi.*

# Fly-in

> Drones are interesting.

## Table of Contents

- [Description](#description)
- [Instructions](#instructions)
- [Algorithm & Implementation Strategy](#algorithm--implementation-strategy)
- [Visual Representation](#visual-representation)
- [Map File Format](#map-file-format)
- [Example](#example)
- [Resources](#resources)

## Description

**Fly-in** is a turn-based simulation engine that routes a fleet of autonomous drones
across a network of connected zones, from a single **start hub** to a single **end hub**,
in as few simulation turns as possible.

The network is described in a custom text format: zones (`hub`, `start_hub`, `end_hub`)
with coordinates and optional metadata, connected by bidirectional links (`connection`).
Each zone has a type — `normal`, `priority`, `restricted`, or `blocked` — that affects how
costly (or even possible) it is to move through, and both zones and connections can carry
capacity limits (`max_drones`, `max_link_capacity`) that cap how many drones may occupy
or cross them at the same time.

Drones move simultaneously, one simulation turn at a time. The core challenge is not
just finding *a* path for each drone, but scheduling all of them together so that they:

- respect every zone's and connection's capacity at every turn,
- correctly account for multi-turn transits through `restricted` zones (2 turns, no
  waiting mid-flight),
- avoid collisions, conflicts, and deadlocks when several drones compete for the same
  zones or links,
- and still reach the end hub in the minimum possible number of turns overall.

The project is implemented from scratch in Python — no graph libraries such as
`networkx` or `graphlib` are used — following a fully object-oriented design (dedicated
classes for zones, connections, drones, the graph, the parser, and the simulation
engine). It parses the map file, computes and schedules drone paths turn by turn,
enforces all movement and occupancy rules, and outputs the step-by-step movement log
(`D<ID>-<zone>` per turn) together with a visual representation of the simulation as it
runs.

## Instructions

### Requirements

- Python 3.10 or later
- `uv` command

### Installation

```bash
make install
```

### Running the simulation

```bash
make run
```

### Debugging

```bash
make debug
```

### Linting / Type-checking

```bash
make lint
```

### Cleaning (cache files)

```bash
make clean
```

## Algorithm & Implementation Strategy

### Algorithm choice

The algorithm used to calculate the path of each drone is a **Dijkstra**. It's a very common choice for graph traversal algorithms. And since **A*** algorithm is diffcult to apply in this project, Dijkstra is an obvious choice. It is ran for **each drone** individualy, each drone taking into account the previous calculated drone's path. Running the algorithm for each drone was important for drone's path optimization. Because depending on paths of other drones, multiple paths can be implied to reach destination in the less possible turns.

This algorithm works by calculating the *cost* of each `hub` in the graph. In our case, the cost is the number of turn needed to access a `hub`. This cost is calculated by looking at how many drone there is on the `hub` we are looking at at each turn of the simulation and doing the same for the connection. Once we have these informations, we can calculate the *cost* which also will depend on the `hub`'s zone type.

Speaking of which **zone types**. Dealing with them was pretty simple. `Blocked` hubs are just ignored, and the algorithm does not even know they exist. `Restricted` hubs are calculated the same way as the others, but taking into account that the drone will need to stop one turn on the connection, and **need** to reach the `hub` after that. And `piority` and `normal` hubs have the same virtual cost. But when we need to choose between multiple hubs with the same *cost*, the priority one(s) will be prefered.

### Complexity

---

#### Time complexity

> *O(D(V+E)log(V))*

---

#### Space complexity

> *O(V+E)*

---

With:
- D: Number of drone
- V: Number of hubs
- E: Number of connections


## Visual Representation

To represent this project, I chose to use **PySide6** (with Qt). This library is perfect for creating **simple applications** and **rendering graphs**.

Also the logs are still printed in the terminal, with the name of the map on top of each log sequence.

### How to use the GUI

---

#### Select a map

Select a map to render in the file tree system on the left side. The directory showed is the `maps` directory of the project, and only `*.txt` files can be selected.

---

#### Run the simulation

Use the **play/pause** button at the bottom of the application to run the simulation.

You can as well see what's happening turn-by-turn by clicking the `|◀` and `▶|` buttons.

Reset/go to the start of the simulation by clicking the `↻` button

## Map File Format

The simulation reads maps in the following format:

- `nb_drones: <number>` — number of drones to route.
- `start_hub: <name> <x> <y> [metadata]` — unique starting zone.
- `end_hub: <name> <x> <y> [metadata]` — unique target zone.
- `hub: <name> <x> <y> [metadata]` — a regular zone.
- `connection: <name1>-<name2> [metadata]` — bidirectional edge between two zones.
- Anything after a `#` are comments and are ignored.

Zone metadata (all optional, in `[key=value ...]` form):

| Key | Default | Description |
|---|---|---|
| `zone` | `normal` | One of `normal`, `restricted`, `priority`, `blocked` |
| `color` | none | Any single-word string, used for visual feedback |
| `max_drones` | `1` | Max drones that can occupy the zone at once (ignored on start/end hubs) |

Connection metadata:

| Key | Default | Description |
|---|---|---|
| `max_link_capacity` | `1` | Max drones that can traverse the connection simultaneously |

Zone movement costs:

| Zone type | Cost |
|---|---|
| `normal` | 1 turn |
| `priority` | 1 turn (preferred by pathfinding) |
| `restricted` | 2 turns (drone must arrive after exactly 2 turns, no waiting mid-connection) |
| `blocked` | Not traversable |

## Example

### Input

```txt
# Some simple map
nb_drones: 5

start_hub: start 0 0 [color=green]
hub: point1 1 0 [color=blue]
hub: point2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-point1
connection: point1-point2
connection: point2-goal
```

### Output

```bash
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

## Resources

- [Graph traversal Wikipedia page](https://en.wikipedia.org/wiki/Graph_traversal)
- [Dijkstra's algorithm Wikipedia page](https://en.wikipedia.org/wikiDijkstra%27s_algorithm)
- [A* search algorithm Wikipedia page](https://en.wikipedia.org/wiki/A*_search_algorithm)
- [Multi-agent pathfinding Wikipedia page](https:/enwikipediaorgwikiMulti-agent_pathfinding)
- [PySide6 python tutorial](https://www.youtube.com/watch?v=9_NGCpM2r7s)

### AI Usage

- Build the structure of this README.md
- Help understanding new concepts
- Typing the docstrings
- Coding the visual representation (but was not used to code anything else)