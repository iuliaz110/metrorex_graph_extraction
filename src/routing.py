# src/routing.py

import networkx as nx
from itertools import islice

WAIT_INITIAL = 3.0
WAIT_TRANSFER = 2.0
DWELL_PER_STOP = 0.5
BALANCED_TRANSFER_PENALTY = 1.5


def _round_minutes(value: float) -> float:
    return round(value, 1)


def build_graph(segments, transfers):
    G = nx.Graph()
    station_lines = {}

    for line, s1, s2, travel_time in segments:
        n1 = (s1, line)
        n2 = (s2, line)

        G.add_edge(
            n1,
            n2,
            time=float(travel_time),
            travel_time=float(travel_time),
            wait_time=0.0,
            dwell_time=DWELL_PER_STOP,
            cost=float(travel_time) + DWELL_PER_STOP,
            kind="ride",
            line=line
        )

        station_lines.setdefault(s1, set()).add(line)
        station_lines.setdefault(s2, set()).add(line)

    for station, transfer_list in transfers.items():
        for line_a, line_b, transfer_time in transfer_list:
            n1 = (station, line_a)
            n2 = (station, line_b)

            G.add_edge(
                n1,
                n2,
                time=float(transfer_time),
                travel_time=float(transfer_time),
                wait_time=WAIT_TRANSFER,
                dwell_time=0.0,
                cost=float(transfer_time) + WAIT_TRANSFER,
                kind="transfer",
                line=None
            )

            station_lines.setdefault(station, set()).add(line_a)
            station_lines.setdefault(station, set()).add(line_b)

    return G, station_lines


def summarize_path(G, path):
    ride_time = 0.0
    transfer_time = 0.0
    waiting_time = WAIT_INITIAL if path else 0.0
    dwell_time = 0.0
    transfers = 0

    stations = []
    lines_used = []
    change_stations = []

    previous_line = None

    for station, line in path:
        if not stations or stations[-1] != station:
            stations.append(station)

        if previous_line is None:
            lines_used.append(line)
        elif previous_line != line:
            lines_used.append(line)
            if not change_stations or change_stations[-1] != station:
                change_stations.append(station)

        previous_line = line

    for u, v in zip(path[:-1], path[1:]):
        edge = G[u][v]

        if edge.get("kind") == "ride":
            ride_time += edge.get("travel_time", edge["time"])
            dwell_time += edge.get("dwell_time", 0.0)

        elif edge.get("kind") == "transfer":
            transfer_time += edge.get("travel_time", edge["time"])
            waiting_time += edge.get("wait_time", 0.0)
            transfers += 1

    total_cost = ride_time + transfer_time + waiting_time + dwell_time

    return {
        "path": path,
        "stations": stations,
        "lines_used": lines_used,
        "change_stations": change_stations,
        "time": _round_minutes(total_cost),
        "weight": _round_minutes(total_cost),
        "ride_time": _round_minutes(ride_time),
        "transfer_time": _round_minutes(transfer_time),
        "waiting_time": _round_minutes(waiting_time),
        "dwell_time": _round_minutes(dwell_time),
        "transfers": transfers,
        "station_count": max(0, len(stations) - 1),
    }


def find_candidate_routes(G, station_lines, start_station, end_station, limit_per_pair=12):
    if start_station not in station_lines or end_station not in station_lines:
        return []

    start_nodes = [(start_station, line) for line in station_lines[start_station]]
    end_nodes = [(end_station, line) for line in station_lines[end_station]]

    routes = []
    seen = set()

    for s in start_nodes:
        for t in end_nodes:
            try:
                paths = nx.shortest_simple_paths(G, s, t, weight="cost")
                for path in islice(paths, limit_per_pair):
                    key = tuple(path)
                    if key in seen:
                        continue
                    seen.add(key)
                    routes.append(summarize_path(G, path))
            except nx.NetworkXNoPath:
                pass

    unique = []
    signatures = set()

    for route in sorted(routes, key=lambda r: (r["weight"], r["transfers"], r["station_count"])):
        sig = (tuple(route["stations"]), tuple(route["lines_used"]))
        if sig not in signatures:
            signatures.add(sig)
            unique.append(route)

    return unique


def choose_route_variants(candidates):
    if not candidates:
        return []

    fastest = min(candidates, key=lambda r: (r["weight"], r["transfers"], r["station_count"]))
    fewest_changes = min(candidates, key=lambda r: (r["transfers"], r["weight"], r["station_count"]))
    balanced = min(
        candidates,
        key=lambda r: (r["weight"] + BALANCED_TRANSFER_PENALTY * r["transfers"], r["station_count"])
    )

    variants = []
    used = set()

    for label, route in [
        ("Cea mai rapidă", fastest),
        ("Puține schimbări", fewest_changes),
        ("Echilibrată", balanced),
    ]:
        sig = (tuple(route["stations"]), tuple(route["lines_used"]))

        if sig in used:
            for alt in candidates:
                alt_sig = (tuple(alt["stations"]), tuple(alt["lines_used"]))
                if alt_sig not in used:
                    route = alt
                    sig = alt_sig
                    break

        used.add(sig)

        item = dict(route)
        item["label"] = label
        variants.append(item)

    return variants