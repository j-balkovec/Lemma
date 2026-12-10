"""Immutable names shared by parsing and structured mathematical evaluation."""

STRUCTURED_NAMES = frozenset(
    {
        "Vector",
        "Matrix",
        "Dot",
        "Transpose",
        "Det",
        "Trace",
        "Inverse",
        "Rank",
        "NullSpace",
        "ColumnSpace",
        "Eigenvalues",
        "Eigenvectors",
        "Adjugate",
        "Conjugate",
        "AsRow",
        "AsColumn",
        "Row",
        "Column",
        "LinSolve",
        "Total",
        "Trapz",
        "Quantity",
        "InUnit",
        "Mean",
        "Length",
        "Shape",
        "Map",
    }
)

# Lowercase spellings of capitalized commands: never read as implicit products.
COMMAND_SPELLINGS = {
    "integrate": "Integrate",
    "solve": "Solve",
    "dsolve": "DSolve",
    "diff": "Diff",
    "limit": "Limit",
    "lim": "Limit",
    "sum": "Sum",
    "simplify": "Simplify",
    "expand": "Expand",
    "factor": "Factor",
    "approx": "Approx",
    "gradient": "Gradient",
    "hessian": "Hessian",
    "jacobian": "Jacobian",
    "at": "At",
    "assuming": "Assuming",
    "piecewise": "Piecewise",
}

DECLARATION_WORDS = frozenset({"real", "positive", "negative", "integer"})

# Reserved lookalikes of canonical spellings; any use is a located error.
LOOKALIKES = {
    "Pi": "pi",
    "PI": "pi",
    "True": "true",
    "False": "false",
    "oo": "infinity",
    "Infinity": "infinity",
    "inf": "infinity",
    "Linsolve": "LinSolve",
    "Asrow": "AsRow",
    "Ascolumn": "AsColumn",
    "Matmul": "the @ operator",
}
