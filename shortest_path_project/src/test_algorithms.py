"""Small correctness checks for the pathfinding implementations."""
from benchmark import solve

def main():
    blocked={(1,1),(2,1)}
    uniform=[[1]*4 for _ in range(4)]
    weighted=[[1,8,1,1],[1,1,1,1],[1,9,1,1],[1,1,1,1]]
    b=solve(blocked,uniform,'BFS')
    d=solve(blocked,uniform,'Dijkstra')
    a=solve(blocked,uniform,'A*')
    assert b['found'] and b['cost']==d['cost']==a['cost']
    d2=solve(blocked,weighted,'Dijkstra')
    a2=solve(blocked,weighted,'A*')
    b2=solve(blocked,weighted,'BFS')
    assert d2['found'] and d2['cost']==a2['cost']
    assert b2['found']
    print('PASS: uniform BFS/Dijkstra/A* costs match')
    print('PASS: weighted Dijkstra/A* costs match')
    print('Weighted BFS cost (not guaranteed optimal):',b2['cost'])

if __name__ == '__main__': main()
