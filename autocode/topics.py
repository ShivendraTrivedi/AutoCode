"""
Topic and difficulty options for problem generation UI.
Codeforces-style difficulty mapping.
"""

# Difficulty: Easy ~ 800-1200, Medium ~ 1200-1600, Hard ~ 1600+
DIFFICULTIES = [
    {"value": "easy", "label": "Easy", "rating_min": 800, "rating_max": 1200},
    {"value": "medium", "label": "Medium", "rating_min": 1200, "rating_max": 1600},
    {"value": "hard", "label": "Hard", "rating_min": 1600, "rating_max": 2400},
]

# Topics: data structures, algorithms, math, other (dropdown-friendly)
DATA_STRUCTURES = [
    "Array", "Linked List", "Stack", "Queue", "Heap / Priority Queue",
    "Hash Table", "Tree", "Binary Search Tree", "Graph", "Trie",
    "Segment Tree", "Fenwick Tree", "Union-Find", "Sparse Table",
    "Deque", "Set", "Map", "String (as structure)", "Matrix",
]

ALGORITHMS = [
    "Sorting", "Binary Search", "Two Pointers", "Sliding Window",
    "Dynamic Programming", "Greedy", "DFS", "BFS", "Backtracking",
    "Divide and Conquer", "Recursion", "Bit Manipulation",
    "Shortest Path (Dijkstra, Bellman-Ford)", "Minimum Spanning Tree",
    "Topological Sort", "Strongly Connected Components", "Maximum Flow",
    "String Matching (KMP, etc.)", "Number Theoretic (GCD, primes)",
    "Combinatorics", "Game Theory", "Meet in the Middle",
]

MATH_TOPICS = [
    "Number Theory", "Modular Arithmetic", "Combinatorics", "Probability",
    "Geometry", "Linear Algebra", "Prime Numbers", "GCD / LCM",
    "Permutations and Combinations", "Recurrence Relations",
    "Inequalities", "Counting", "Graph Theory (math)",
]

OTHER_TOPICS = [
    "Implementation", "Simulation", "Ad Hoc", "Constructive",
    "Interactive", "Other / Open",
]

# Combined topics: two or more areas (dropdown-friendly)
COMBINED_TOPICS = [
    "Dynamic Programming + Array",
    "Dynamic Programming + String",
    "Dynamic Programming + Graph",
    "Dynamic Programming + Tree",
    "Greedy + Sorting",
    "Greedy + Heap / Priority Queue",
    "Greedy + Two Pointers",
    "Binary Search + Array",
    "Binary Search + Answer",
    "Graph + BFS / DFS",
    "Graph + Shortest Path",
    "Graph + Topological Sort",
    "Tree + DFS",
    "Tree + Segment Tree",
    "Segment Tree + Array",
    "Two Pointers + Sliding Window",
    "Hash Table + Array",
    "Stack + String",
    "Bit Manipulation + DP",
    "Number Theory + Combinatorics",
    "Geometry + Binary Search",
    "Meet in the Middle + Bit Manipulation",
    "Union-Find + Graph",
    "Prefix Sum + Array",
    "Backtracking + Pruning",
]

# Flatten for a single "Topic" dropdown: group by category
TOPIC_OPTIONS = [
    {"group": "Data Structures", "options": DATA_STRUCTURES},
    {"group": "Algorithms", "options": ALGORITHMS},
    {"group": "Mathematical", "options": MATH_TOPICS},
    {"group": "Combined Topics", "options": COMBINED_TOPICS},
    {"group": "Other", "options": OTHER_TOPICS},
]

def get_all_topic_values():
    """Flat list of all topic strings for API."""
    out = []
    for g in TOPIC_OPTIONS:
        out.extend(g["options"])
    return out
