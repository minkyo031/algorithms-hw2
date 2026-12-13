#!/usr/bin/env python3
"""Reproducible BFS, Dijkstra and A* grid pathfinding benchmark."""
from __future__ import annotations
import argparse, csv, heapq, math, random, statistics, time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZES = (20, 50, 100, 200)
DENSITIES = (0.10, 0.25, 0.40)
MAPS_PER_CONDITION = 20
REPEATS = 5


def make_map(n: int, density: float, rng: random.Random):
    """Create an obstacle map while preserving a valid monotone route."""
    moves = ['D'] * (n - 1) + ['R'] * (n - 1)
    rng.shuffle(moves)
    route = {(0, 0)}
    r = c = 0
    for move in moves:
        if move == 'D': r += 1
        else: c += 1
        route.add((r, c))
    obstacle_count = round(n * n * density)
    candidates = [(i, j) for i in range(n) for j in range(n) if (i, j) not in route]
    blocked = set(rng.sample(candidates, obstacle_count))
    uniform = [[1] * n for _ in range(n)]
    weighted = [[rng.randint(1, 9) for _ in range(n)] for _ in range(n)]
    return blocked, uniform, weighted, route


def solve(grid, weights, algorithm: str):
    n = len(weights)
    start, goal = (0, 0), (n - 1, n - 1)
    inf = math.inf
    dist, parent = {start: 0}, {}
    expanded, max_frontier = 0, 1
    if algorithm == 'BFS':
        frontier = deque([start])
        while frontier:
            cur = frontier.popleft()
            expanded += 1
            if cur == goal: break
            r, c = cur
            for nxt in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                nr, nc = nxt
                if 0 <= nr < n and 0 <= nc < n and nxt not in grid and nxt not in dist:
                    dist[nxt] = dist[cur] + weights[nr][nc]
                    parent[nxt] = cur
                    frontier.append(nxt)
            max_frontier = max(max_frontier, len(frontier))
    elif algorithm in ('Dijkstra', 'A*'):
        def heuristic(p):
            return abs(p[0] - goal[0]) + abs(p[1] - goal[1])
        counter = 0
        frontier = [(heuristic(start) if algorithm == 'A*' else 0, 0, counter, 0, start)]
        while frontier:
            _, _, _, g, cur = heapq.heappop(frontier)
            if g != dist.get(cur, inf): continue
            expanded += 1
            if cur == goal: break
            r, c = cur
            for nxt in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                nr, nc = nxt
                if 0 <= nr < n and 0 <= nc < n and nxt not in grid:
                    ng = g + weights[nr][nc]
                    if ng < dist.get(nxt, inf):
                        dist[nxt], parent[nxt] = ng, cur
                        counter += 1
                        priority = ng + (heuristic(nxt) if algorithm == 'A*' else 0)
                        heapq.heappush(frontier, (priority, -ng if algorithm == 'A*' else 0, counter, ng, nxt))
            max_frontier = max(max_frontier, len(frontier))
    else:
        raise ValueError("algorithm must be BFS, Dijkstra, or A*")
    if goal not in dist:
        return {'found': False, 'cost': None, 'steps': None, 'expanded': expanded,
                'max_frontier': max_frontier, 'path': []}
    path = [goal]
    while path[-1] != start: path.append(parent[path[-1]])
    path.reverse()
    return {'found': True, 'cost': dist[goal], 'steps': len(path)-1,
            'expanded': expanded, 'max_frontier': max_frontier, 'path': path}


def summarize(rows):
    grouped = {}
    for row in rows:
        key = (int(row['size']), float(row['obstacle_ratio']), row['scenario'], row['algorithm'])
        grouped.setdefault(key, []).append(row)
    out = ROOT / 'results' / 'summary.csv'
    out.parent.mkdir(exist_ok=True)
    fields = ['size','obstacle_ratio','scenario','algorithm','runs','mean_runtime_ms','sd_runtime_ms',
              'mean_expanded_nodes','mean_max_frontier','mean_path_cost','mean_path_steps','success_rate']
    with out.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for key, group in sorted(grouped.items()):
            times = [float(x['runtime_ms']) for x in group]
            found = [x for x in group if x['found'] == 'True']
            def avg(field):
                vals = [float(x[field]) for x in found if x[field] not in ('', 'None')]
                return statistics.mean(vals) if vals else ''
            w.writerow(dict(zip(fields, [*key, len(group), f'{statistics.mean(times):.6f}',
                f'{statistics.stdev(times):.6f}' if len(times)>1 else '0', f'{avg("expanded_nodes")}',
                f'{avg("max_frontier")}', f'{avg("path_cost")}', f'{avg("path_steps")}',
                f'{len(found)/len(group):.4f}'])))


def run_benchmark(seed, selected_sizes=SIZES, maps_per_condition=MAPS_PER_CONDITION, repeats=REPEATS):
    rng = random.Random(seed)
    (ROOT/'results').mkdir(exist_ok=True)
    rows, map_records = [], []
    for n in selected_sizes:
        for density in DENSITIES:
            for map_id in range(maps_per_condition):
                blocked, uniform, weighted, route = make_map(n, density, rng)
                map_records.append((n, density, map_id, blocked, weighted))
                for scenario, costs in (('uniform', uniform), ('weighted_1_to_9', weighted)):
                    for algorithm in ('BFS', 'Dijkstra', 'A*'):
                        for repeat in range(repeats):
                            t0 = time.perf_counter_ns()
                            result = solve(blocked, costs, algorithm)
                            elapsed = (time.perf_counter_ns()-t0)/1_000_000
                            rows.append({'size':n,'obstacle_ratio':density,'map_id':map_id,
                                'scenario':scenario,'algorithm':algorithm,'repeat':repeat+1,
                                'runtime_ms':f'{elapsed:.6f}','found':result['found'],
                                'path_cost':result['cost'],'path_steps':result['steps'],
                                'expanded_nodes':result['expanded'],'max_frontier':result['max_frontier']})
    raw = ROOT/'results'/('raw_measurements_'+'_'.join(map(str,selected_sizes))+'.csv')
    with raw.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summarize(rows)
    print(f'Completed {len(rows)} runs. Raw data: {raw}')


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=20261213)
    p.add_argument('--size',type=int,choices=SIZES,action='append')
    p.add_argument('--maps',type=int,default=MAPS_PER_CONDITION)
    p.add_argument('--repeats',type=int,default=REPEATS)
    a=p.parse_args()
    run_benchmark(a.seed,a.size or SIZES,a.maps,a.repeats)
