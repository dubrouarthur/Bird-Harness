"""Alternative, fixed panel. No custom task selection from results."""

import compare_hlb

PANEL = ("polyglot-c-py", "distribution-search", "largest-eigenval", "gcode-to-text")

if __name__ == "__main__":
    compare_hlb.TASKS = PANEL
    compare_hlb.main()
