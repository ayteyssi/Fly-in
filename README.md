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

<!--
TODO (required section): Detailed description of your algorithm choices and implementation strategy.
Suggested points to cover:
- Which pathfinding algorithm(s) you implemented and why (e.g., BFS/Dijkstra/A* variant,
  since networkx/graphlib and similar libraries are forbidden)
- How you modeled the graph in an object-oriented way (classes for Zone, Connection, Drone, Simulation, etc.)
- How you handle simultaneous movement, turn scheduling, and conflict/deadlock avoidance
- How you account for zone types (normal/restricted/priority/blocked) and their movement costs
- How you enforce zone capacity (max_drones) and connection capacity (max_link_capacity)
- How multi-turn movement into restricted zones is handled (drone "in flight" on a connection)
- Time/space complexity of your approach
- Whether paths are recomputed or cached, and how that affects performance
-->

## Visual Representation

<!--
TODO (required section): Documentation of the visual representation features and how they
enhance the user experience.
Suggested points to cover:
- Whether you implemented colored terminal output, a graphical interface, or both
- What information is shown (zone states, drone positions, colors from the map file, etc.)
- How it helps a reader understand the simulation as it runs
-->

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