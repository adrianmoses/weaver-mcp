"""Text similarity utilities for column name matching."""

from rapidfuzz.distance import Levenshtein


def levenshtein_distance(s1: str, s2: str) -> int:
    """
    Compute the Levenshtein (edit) distance between two strings.

    Args:
        s1: First string
        s2: Second string

    Returns:
        Number of single-character edits (insertions, deletions, substitutions)
        needed to transform s1 into s2.
    """
    return Levenshtein.distance(s1, s2)


def normalized_similarity(s1: str, s2: str) -> float:
    """
    Compute normalized similarity between two strings.

    Returns a value between 0 (completely different) and 1 (identical).

    Args:
        s1: First string
        s2: Second string

    Returns:
        Similarity score from 0 to 1
    """
    return Levenshtein.normalized_similarity(s1, s2)


# Common abbreviations in column names
ABBREVIATIONS = {
    "addr": "address",
    "amt": "amount",
    "cat": "category",
    "cust": "customer",
    "desc": "description",
    "dob": "dateofbirth",
    "dt": "date",
    "fname": "firstname",
    "id": "identifier",
    "lname": "lastname",
    "msg": "message",
    "num": "number",
    "org": "organization",
    "phn": "phone",
    "ph": "phone",
    "qty": "quantity",
    "ssn": "socialsecuritynumber",
    "tel": "telephone",
    "tx": "transaction",
    "txn": "transaction",
    "zip": "zipcode",
}


def expand_abbreviations(name: str) -> str:
    """
    Expand common abbreviations in column names.

    Handles underscores and common naming patterns.

    Args:
        name: Column name to expand

    Returns:
        Expanded column name with abbreviations replaced
    """
    # Normalize: lowercase and replace separators
    normalized = name.lower().replace("-", "_").replace(" ", "_")

    # Split on underscores
    parts = normalized.split("_")

    # Expand each part
    expanded_parts = []
    for part in parts:
        if part in ABBREVIATIONS:
            expanded_parts.append(ABBREVIATIONS[part])
        else:
            expanded_parts.append(part)

    return "_".join(expanded_parts)


def column_name_similarity(name1: str, name2: str) -> float:
    """
    Compute similarity between two column names.

    Normalizes names, expands abbreviations, and computes similarity.

    Args:
        name1: First column name
        name2: Second column name

    Returns:
        Similarity score from 0 to 1
    """
    # Normalize both names
    n1 = name1.lower().replace("-", "_").replace(" ", "_")
    n2 = name2.lower().replace("-", "_").replace(" ", "_")

    # Exact match after normalization
    if n1 == n2:
        return 1.0

    # Try with abbreviation expansion
    expanded1 = expand_abbreviations(name1)
    expanded2 = expand_abbreviations(name2)

    if expanded1 == expanded2:
        return 0.95  # Slightly lower than exact match

    # Compute similarity on expanded forms
    return normalized_similarity(expanded1, expanded2)
