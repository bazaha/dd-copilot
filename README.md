# CIDD Framework (Python Skeleton)

[cite_start]This project provides the Python framework for the "Collaborative Intelligence Drug Design (CIDD)" paper (arXiv:2503.01376v1)[cite: 1].

[cite_start]It fully implements the LLM-powered **LEDD** (LLM-Enhanced Drug Designer) modules described in Appendix A , using their specified prompts.

## Concept

[cite_start]The core logic is in `orchestrator.py`, which follows the paper's pipeline :
1.  **SBIG** generates a raw molecule (`x_0`).
2.  The molecule is docked and analyzed to get an interaction report (`I_0`).
3.  [cite_start]A loop runs `N` times (e.g., 5 [cite: 225]):
    a.  **Design Module** proposes changes (`D_i`).
    b.  A new molecule (`x_i`) is generated.
    c.  The new molecule is docked and analyzed (`I_i`).
    d.  **Reflection Module** evaluates the changes (`R_i`).
4.  **Selection Module** reviews all `N` designs and picks the best one (`x_best`).

## Dependencies (User Installation Required)

This code skeleton requires you to install and wire up several external tools:

**Python Libraries:**
* [cite_start]`openai`: To call the LLM (the paper uses GPT-4o [cite: 225]).
* [cite_start]`rdkit-pypi`: Required for BRICS fragmentation  and general cheminformatics.
* *(Potentially)* `subprocess`: To call external command-line tools.

**External Software (Must be installed separately):**
* [cite_start]**3D-SBDD Model:** A model like `DecompDiff` (used by the paper [cite: 225]) for the SBIG step.
* [cite_start]**Docking Tool:** `AutoDock Vina` [cite: 470] or similar.
* [cite_start]**Interaction Profiler:** `PLIP`[cite: 466].

The functions you need to edit to integrate these tools are in `external_tools.py`.