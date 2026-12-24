"""Grid / swing geometry. Everything about ONE hand is expressed in the right-hand frame
(the left hand is mirrored into it), so every rule is written once."""
DIRV = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-1, 1), 5: (1, 1), 6: (-1, -1), 7: (1, -1), 8: (0, 0)}
MIRD = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6, 8: 8}
FORE, BACK = 0, 1
# wrist roll (deg) of a cut for each parity; opposite cuts share the same roll => perfect flow = 0 change
_F = {1: 0, 7: 45, 3: 90, 5: 135, 0: 180, 4: -135, 2: -90, 6: -45}
_B = {0: 0, 4: 45, 2: 90, 6: 135, 1: 180, 7: -135, 3: -90, 5: -45}
def roll(d, p): return (_F if p == FORE else _B)[d]
def mir(x, y, d): return 3 - x, y, MIRD[d]
def to_hand(hand, x, y, d): return (x, y, d) if hand == 1 else mir(x, y, d)   # involution
def cell_ahead(x, y, d, k=1): return x + DIRV[d][0] * k, y + DIRV[d][1] * k

# multi-note swings in right-hand frame: direction -> list of note-cell lists, first cell is hit first
STACKS = {
    1: [[(3, 1), (3, 0)], [(2, 2), (2, 0)], [(3, 2), (3, 1)], [(3, 2), (3, 0)]],
    0: [[(3, 0), (3, 1)], [(2, 0), (2, 2)], [(3, 1), (3, 2)], [(3, 0), (3, 2)]],
    5: [[(2, 0), (3, 1)]],
    6: [[(3, 1), (2, 0)]],
    3: [[(2, 0), (3, 0)], [(2, 2), (3, 2)]],
    2: [[(3, 0), (2, 0)], [(3, 2), (2, 2)]],
}
# chains (burst sliders): head cell, dir -> tail cell
CHAINS = {
    1: [((3, 2), (3, 0)), ((2, 2), (2, 0))],
    0: [((3, 0), (3, 2)), ((2, 0), (2, 2))],
    5: [((2, 0), (3, 1)), ((2, 0), (3, 2))],
    7: [((2, 2), (3, 1)), ((2, 2), (3, 0))],
    3: [((2, 0), (3, 0)), ((2, 2), (3, 2))],
}
