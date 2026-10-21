from itertools import combinations

def minimal_conflicts(feasibility, subset, bought=(), maximum=None, pairwise_only=False):
    """Inclusion-minimal proven infeasible candidate subsets.

    Enumerating by cardinality finds all conflicts for K<=12. A truncated list is
    still usable as a weaker necessary-condition bound, never a complete list.
    """
    subset = tuple(sorted(subset))
    found = []
    for size in range(2, (2 if pairwise_only else len(subset)) + 1):
        for candidate in combinations(subset, size):
            if any(set(c).issubset(candidate) for c in found):
                continue
            result = feasibility.solve(candidate, bought)
            if result.proven_infeasible:
                found.append(candidate)
                if maximum is not None and len(found) >= maximum:
                    return found
    return found

def shrink_conflict(feasibility, subset, bought=()):
    current = list(subset)
    if not feasibility.solve(current, bought).proven_infeasible:
        return None
    for h in list(current):
        proposal = [i for i in current if i != h]
        if proposal and feasibility.solve(proposal, bought).proven_infeasible:
            current = proposal
    return tuple(current)
