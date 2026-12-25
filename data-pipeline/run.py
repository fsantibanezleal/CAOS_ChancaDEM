#!/usr/bin/env python3
"""Repo-local build tooling. Invoked BY PATH, never installed, never a distribution.

``run.py history-match ...`` is the history-matching command of the laboratory-jaw particle simulation (pipeline/dem/history_match.py) and
``run.py seed-replicates ...`` runs the points of one of its waves again with other seeds (pipeline/dem/seed_replicates.py);
``run.py drawn-chamber ...`` builds the document of the runs in the chamber the paper draws (pipeline/dem/drawn_chamber.py); every other
command is the pipeline's (``run.py jaw-tests`` builds the study of the open jaw tests).
"""
import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "history-match":
        from pipeline.dem.history_match import main as history_match

        sys.exit(history_match(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "seed-replicates":
        from pipeline.dem.seed_replicates import main as seed_replicates

        sys.exit(seed_replicates(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "drawn-chamber":
        from pipeline.dem.drawn_chamber import main as drawn_chamber

        sys.exit(drawn_chamber(sys.argv[2:]))
    from pipeline.pipeline import main

    main()
