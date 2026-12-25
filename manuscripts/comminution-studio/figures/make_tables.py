#!/usr/bin/env python3
"""Regenerate every result table of the ChancaDEM technical report from the COMMITTED artifacts and the product's code.

Each table is written as a LaTeX fragment (the booktabs ``tabular`` body, or a ``longtable`` for the appendix schemas) into
``manuscripts/comminution-studio/tex/tables/``; ``main.tex`` holds the float, its caption and its label and inputs the
fragment, so a new bake regenerates the numbers instead of retyping them. The SHA-256 digests of the artifacts the report
reads are written to ``manuscripts/comminution-studio/data/sha256.txt``.

Sources read (nothing else):
  data/examples/hp500-surveys.csv, data/examples/params.csv           the two source tables
  data/derived/manifests/*.json, data/derived/*/trace.json            the 27 baked cases
  data/derived/hp500/backbone.json, loo.json, crusherbayes.json       the HP500 documents
  data/derived/hp500/comparison.json                                  the paired comparison (tab-comparison)
  data/derived/readiness.json                                         the readiness rows (the counts the text states)
  data-pipeline/pipeline/model/crusher/ (evaluate, campaign)          the drift response of survey 1 (numbers-drift)
  data/derived/model-metrics.json, data/derived/models/*.json         the learned models
  docs/contracts/catalog.md, docs/contracts/schemas/*.schema.json     the data contracts
  data-pipeline/pipeline/model/crusher/ (KMODEL, CAP, REF_THROW_MM), data-pipeline/pipeline/model/sweep.py (RANGES)
  manuscripts/comminution-studio/data/resources.json                  the measured stages (measure_resources.py)
  figures/heldout_uq.py                                               the bootstrap over surveys and the published
                                                                      throughput model of Rocha et al. (tab-uncertainty)
  data-pipeline/pipeline/model/crusher/labjaw.py, tests/test_labjaw.py  the laboratory-jaw module and the printed Table 2 of
                                                                      Sastri 1994 as the test holds it (tab-sastri-table2,
                                                                      numbers-labjaw)
  data/derived/dem/jaw-lab.json                                       the laboratory-jaw document (tab-dem-runs, tab-dem-runs-second,
                                                                      tab-dem-runs-third, tab-dem-sides, tab-dem-pb, tab-dem-decisions, tab-dem-model,
                                                                      tab-dem-limits, numbers-dem-results)
  manuscripts/comminution-studio/data/crushdem-jaw-study.json         a copy of the study record of the package crushdem
                                                                      (validation/results/jaw_study.json at its release), with its
                                                                      digest in data/sha256.txt (tab-dem-study-design,
                                                                      tab-dem-study-results, tab-dem-study-mechanics, tab-dem-held,
                                                                      numbers-dem-study, and the cross-check of the product's runs
                                                                      against the study's); skipped when the copy is absent
  manuscripts/comminution-studio/data/crushdem-jaw-study-feed.json    a copy of the study record of the feed of crushdem 0.8.0
                                                                      (validation/results/jaw_study.json at that release), with its
                                                                      digest in data/sha256.txt (tab-dem-feed-study,
                                                                      numbers-dem-feed-study, and the cross-check of the product's
                                                                      nine runs against the study's); skipped when the copy is absent
  manuscripts/comminution-studio/data/dem-jaw-lab-tabulated-contact.json  the laboratory-jaw document of the runs with the contact
                                                                      the paper tabulates and the replacement without the two
                                                                      bounds (the package's settings released; the document of
                                                                      the tag v0.15.000, byte for byte), with its digest in
                                                                      data/sha256.txt (numbers-dem-tabulated)
  the installed package crushdem (crushdem.cases.barrios2020, crushdem.machines)  the laboratory jaw case: its machine, contacts,
                                                                      ore derivation and digitised measurements
                                                                      (tab-dem-parameters, tab-lab-measured); skipped, with the
                                                                      committed fragments kept, when the package is not importable

Run:  python manuscripts/comminution-studio/figures/make_tables.py     (any working directory; numpy only)
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "tex" / "tables"
DATA = HERE.parent / "data"
DER = ROOT / "data" / "derived"
HP = DER / "hp500"
sys.path.insert(0, str(ROOT / "data-pipeline"))

from pipeline.model.crusher.capacity import CAP, HP500_QREF  # noqa: E402
from pipeline.model.crusher.classification import KMODEL  # noqa: E402
from pipeline.model.crusher.machines import REF_THROW_MM  # noqa: E402
from pipeline.model.sweep import RANGES  # noqa: E402

DASH = "--"
from pipeline.model.crusher.breakage import t10_of as _t10_of  # noqa: E402
import inspect  # noqa: E402

ENGINE_A = float(inspect.signature(_t10_of).parameters["a"].default)  # the A of the engine's t10_of, read from its code [percent]
MACHINE_NAME = {"cone-sec": "secondary cone", "cone-tert": "tertiary cone", "cone-short-head": "short-head cone",
                "gyratory": "gyratory", "jaw": "jaw"}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def tex(s: object) -> str:
    """Escape a plain string for LaTeX text mode (ASCII output)."""
    s = str(s)
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    s = "".join(rep.get(c, c) for c in s)
    uni = {"≥": r"$\geq$", "≤": r"$\leq$", "≈": r"$\approx$", "×": r"$\times$", "−": "-",
           "\u2013": "--", "\u2014": ", ", "\u2192": "to","±": r"$\pm$", "é": r"\'e", "á": r"\'a",
           "ó": r"\'o", "í": r"\'i", "ú": r"\'u", "ñ": r"\~n", "’": "'", "“": "``",
           "”": "''", "²": r"$^2$", "μ": r"$\mu$"}
    s = "".join(uni.get(c, c) for c in s)
    return s.encode("ascii", "replace").decode("ascii").replace("?", "?")


def num(v: object, nd: int = 2) -> str:
    if v is None:
        return DASH
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, float)):
        return f"${v:.{nd}f}$"
    return tex(v)


def write(name: str, body: str, by: str = "make_tables.py") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.tex").write_text(f"% generated by figures/{by}; do not edit by hand\n" + body + "\n",
                                     encoding="utf-8", newline="\n")


def tabular(spec: str, head: list[str], rows: list[list[str]], groups: str = "") -> str:
    lines = [r"\begin{tabular}{" + spec + "}", r"\toprule"]
    if groups:
        lines.append(groups)
    lines.append(" & ".join(head) + r" \\")
    lines.append(r"\midrule")
    lines += [" & ".join(r) + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------------------------------
# the source tables and the cases
# ------------------------------------------------------------------------------------------------------------------------
def tab_surveys() -> None:
    bb = _json(HP / "backbone.json")["surveys"]
    rows = []
    for s in bb:
        m, b = s["measured"], s["backbone"]
        rows.append([str(s["n"]), num(m["css_mm"], 0), num(m["f80_mm"], 0), num(m["feed_tph"], 0), num(m["power_kw"], 0),
                     num(b["f80_model_mm"], 2), num(b["p80_mm"], 2), num(b["throughput_tph"], 1),
                     num(b["bond_power_kw"], 1), num(b["calibrated_power_kw"], 1)])
    groups = (r" & \multicolumn{4}{c}{Measured (Table A1)} & \multicolumn{5}{c}{Calibrated engine} \\"
              r" \cmidrule(lr){2-5}\cmidrule(lr){6-10}")
    head = ["Survey", "CSS (mm)", "$f_{80}$ (mm)", "Feed (t/h)", "Power (kW)", "$F_{80}$ (mm)", "$P_{80}$ (mm)",
            "$Q$ (t/h)", "Bond (kW)", "$P_c$ (kW)"]
    write("tab-surveys", tabular("@{}r rrrr rrrrr@{}", head, rows, groups))


def tab_cases() -> None:
    idx = _json(DER / "manifests" / "index.json")
    rows = []
    for c in idx["cases"]:
        m = _json(DER / "manifests" / f"{c['case_id']}.json")
        s = _json(DER / c["case_id"] / "trace.json")["summary"]
        p = m["params"]
        rows.append([tex(c["case_id"]), tex(MACHINE_NAME[p["machine"]]), num(p["css_mm"], 0), num(p["throw_mm"], 0),
                     num(p["speed_rpm"], 0), num(s["f80_mm"], 1), num(s["p80_mm"], 1), num(s["reduction_ratio"], 2),
                     num(s["throughput_tph"], 0), num(s["power_kw"], 0), tex(s["regime"]),
                     "yes" if s["valid"] else "no"])
    head = ["Case", "Machine", "CSS", "Throw", "Speed", "$F_{80}$", "$P_{80}$", "$F_{80}/P_{80}$", "$Q$", "Power",
            "Regime", "Valid"]
    units = [r"\multicolumn{1}{c}{}", "", "(mm)", "(mm)", "(rpm)", "(mm)", "(mm)", "", "(t/h)", "(kW)", "", ""]
    body = tabular("@{}l l rrr rrr rr l l@{}", head, rows)
    body = body.replace(r"\midrule", " & ".join(units) + r" \\" + "\n" + r"\midrule", 1)
    write("tab-cases", body)


def tab_machines() -> None:
    rows = []
    for mach in ("gyratory", "jaw", "cone-sec", "cone-tert", "cone-short-head"):
        k, c, r = KMODEL[mach], CAP[mach], RANGES[mach]
        rows.append([tex(MACHINE_NAME[mach]), num(k.k1a, 1), num(k.k1b, 2), num(k.k2a, 1), num(k.k2b, 2), num(k.k3, 1),
                     num(REF_THROW_MM[mach], 0), num(c.q_ref, 0), num(c.speed_opt, 0), num(c.ref_gap_mm, 0),
                     f"${r['css_mm'][0]:g}$--${r['css_mm'][1]:g}$", f"${r['speed_rpm'][0]:g}$--${r['speed_rpm'][1]:g}$"])
    head = ["Machine", "$a_1$", "$b_1$", "$a_2$", "$b_2$", "$K_3$", "$T_{ref}$", "$Q_{ref}$", "$N_{opt}$", "$g_{ref}$",
            "CSS range", "Speed range"]
    units = ["", "(mm)", "", "(mm)", "", "", "(mm)", "(t/h)", "(rpm)", "(mm)", "(mm)", "(rpm)"]
    body = tabular("@{}l rrrrr r rrr rr@{}", head, rows)
    body = body.replace(r"\midrule", " & ".join(units) + r" \\" + "\n" + r"\midrule", 1)
    write("tab-machines", body)


# ------------------------------------------------------------------------------------------------------------------------
# CrusherCal and the benchmark
# ------------------------------------------------------------------------------------------------------------------------
def tab_power_parity() -> None:
    pp = _json(HP / "loo.json")["power_parity"]
    names = [("constant_mean", "Constant mean of the ten surveys"), ("bare_bond", "Bare Bond draw $P_d$"),
             ("engine_pc_1p30_110", r"Published form $1.30\,P_d + 110$"), ("refit_pc", r"Refit form $\zeta P_d + P_n$")]
    rows = [[n, num(pp[k]["mape_pct"]), num(pp[k]["rmse"]), num(pp[k]["r2"], 3), num(pp[k]["maxdev_pct"])]
            for k, n in names]
    write("tab-power-parity", tabular("@{}l rrrr@{}", ["Power estimate (in sample)", "MAPE (\\%)", "RMSE (kW)", "$R^2$",
                                                       "Max. dev. (\\%)"], rows))


BENCH = [("constant_mean", "Constant mean"), ("M1_label_shuffle", "Label-shuffle control"),
         ("M0_backbone", "Calibrated backbone"), ("M1_residual", "Backbone with bounded residual"),
         ("M2_freeform", "Free-form fit on CSS and $f_{80}$"), ("B_lin", "Setting-only line"),
         ("Morrell", "Morrell, through the origin"), ("Morrell_noload", "Morrell with a no-load term")]
# the three BENCH rows that crusherbayes.json also scores: its comparator key (the key) and the loo.json row (the value)
BENCH_COMPARATOR_ROW = {"M0": "M0_backbone", "M2": "M2_freeform", "B_lin": "B_lin"}
BENCH_ROW_COMPARATOR = {row: comp for comp, row in BENCH_COMPARATOR_ROW.items()}


def tab_bench() -> None:
    loo = _json(HP / "loo.json")["loo"]
    cb = _json(HP / "crusherbayes.json")
    rows = []
    for key, name in BENCH:
        comp = BENCH_ROW_COMPARATOR.get(key)
        row = [name]
        for t in ("tph", "kW"):
            s = loo[t]["strict"].get(key)
            c = cb["comparators"][t].get(comp) if comp else None
            if s is None:
                row += [DASH] * 5
                continue
            row += [num(s["mape_pct"]), num(s["rmse"], 1), num(s["r2"], 3),
                    num(c["coverage_80"], 2) if c else DASH, num(c["mean_width"], 1) if c else DASH]
        rows.append(row)
    row = ["CrusherBayes (posterior predictive)"]
    for t in ("tph", "kW"):
        s = cb["loo"][t]["scores"]
        row += [num(s["mape_pct"]), num(s["rmse"], 1), DASH, num(s["coverage_80"], 2), num(s["mean_width"], 1)]
    rows.append(row)
    groups = (r" & \multicolumn{5}{c}{Throughput (t/h)} & \multicolumn{5}{c}{Power (kW)} \\"
              r" \cmidrule(lr){2-6}\cmidrule(lr){7-11}")
    head = ["Method", "MAPE", "RMSE", "$R^2$", "Cov.", "Width", "MAPE", "RMSE", "$R^2$", "Cov.", "Width"]
    write("tab-bench", tabular("@{}l rrrrr rrrrr@{}", head, rows, groups))


def tab_lpd() -> None:
    cb = _json(HP / "crusherbayes.json")
    rows = []
    for comp, name in {"B_lin": "Setting-only line", "M0": "Calibrated backbone", "M2": "Free-form fit"}.items():
        rows.append([name] + [num(cb["comparators"][t][comp]["lpd_mean"], 3) for t in ("tph", "kW")])
    rows.append(["CrusherBayes"] + [num(cb["loo"][t]["scores"]["lpd_mean"], 3) for t in ("tph", "kW")])
    write("tab-lpd", tabular("@{}l rr@{}", ["Method", "Throughput", "Power"], rows))


def tab_leaky() -> None:
    loo = _json(HP / "loo.json")["loo"]
    rows = []
    for key, name in BENCH:
        row = [name]
        for t in ("tph", "kW"):
            s, lk = loo[t]["strict"].get(key), loo[t]["leaky"].get(key)
            if s is None:
                row += [DASH] * 3
            else:
                row += [num(s["mape_pct"]), num(lk["mape_pct"]), num(s["mape_pct"] - lk["mape_pct"])]
        rows.append(row)
    groups = (r" & \multicolumn{3}{c}{Throughput MAPE (\%)} & \multicolumn{3}{c}{Power MAPE (\%)} \\"
              r" \cmidrule(lr){2-4}\cmidrule(lr){5-7}")
    head = ["Method", "Strict", "Leaky", "Gap", "Strict", "Leaky", "Gap"]
    write("tab-leaky", tabular("@{}l rrr rrr@{}", head, rows, groups))


UQ_ROWS = {"constant_mean": "Constant mean", "label_shuffle": "Label-shuffle control", "M0": "Calibrated backbone",
           "M1": "Backbone with bounded residual", "M2": "Free-form fit on CSS and $f_{80}$", "B_lin": "Setting-only line",
           "Morrell": "Morrell, through the origin", "Morrell_noload": "Morrell with a no-load term",
           "CrusherBayes": "CrusherBayes (predictive mean)",
           "Rocha_published": r"Rocha et al.\ throughput model, $\lambda_{\mathrm R}=0.84$",
           "Rocha_refit": r"Rocha et al.\ throughput model, $\lambda_{\mathrm R}$ refit per fold"}
UQ_MACRO = {"constant_mean": "Mean", "label_shuffle": "Shuf", "M0": "Bb", "M1": "Res", "M2": "Free", "B_lin": "Line",
            "Morrell": "Mor", "Morrell_noload": "Mornl", "CrusherBayes": "Cb", "Rocha_published": "Rocha",
            "Rocha_refit": "Rocharef"}


def _ci(v: float, lo: float, hi: float, sign: bool = False) -> str:
    """A value with its interval in brackets, compact enough for a seven-column table."""
    f = "+.2f" if sign else ".2f"
    g = "+.1f" if sign else ".1f"
    return f"${v:{f}}$ [${lo:{g}}$, ${hi:{g}}$]"


def tab_uncertainty() -> None:
    """The bootstrap over surveys of every held-out MAPE and of the paired differences (figures/heldout_uq.py), and the
    published throughput model of Rocha et al. run on the surveys; with the macros the text cites."""
    import heldout_uq as uq

    errs = uq.heldout_errors()
    res = uq.bootstrap(errs)
    rows = []
    for key, name in UQ_ROWS.items():
        row = [name]
        q = res["tph"].get(key)
        row += ([_ci(q["mape"], q["lo"], q["hi"]),
                 DASH if key == "B_lin" else _ci(q["d_B_lin"], q["d_B_lin_lo"], q["d_B_lin_hi"], True),
                 DASH if key == "M0" else _ci(q["d_M0"], q["d_M0_lo"], q["d_M0_hi"], True)] if q else [DASH] * 3)
        p = res["kW"].get(key)
        row += ([_ci(p["mape"], p["lo"], p["hi"]),
                 DASH if key == "B_lin" else _ci(p["d_B_lin"], p["d_B_lin_lo"], p["d_B_lin_hi"], True)] if p else [DASH] * 2)
        rows.append(row)
    groups = (r" & \multicolumn{3}{c}{Throughput} & \multicolumn{2}{c}{Power} \\"
              r" \cmidrule(lr){2-4}\cmidrule(lr){5-6}")
    head = ["Predictor", r"MAPE [95\%]", "Minus line", "Minus backbone", r"MAPE [95\%]", "Minus line"]
    write("tab-uncertainty", tabular("@{}l rrr rr@{}", head, rows, groups))

    macros = [f"\\newcommand{{\\uqB}}{{{uq.B:,}}}".replace(",", "{,}"), f"\\newcommand{{\\uqSeed}}{{{uq.BOOT_SEED}}}"]
    for t, tl in (("tph", "Q"), ("kW", "P")):
        for key, r in res[t].items():
            m = "uq" + tl + UQ_MACRO[key]
            vals = {"": r["mape"], "lo": r["lo"], "hi": r["hi"], "dl": r["d_B_lin"], "dllo": r["d_B_lin_lo"],
                    "dlhi": r["d_B_lin_hi"], "db": r["d_M0"], "dblo": r["d_M0_lo"], "dbhi": r["d_M0_hi"]}
            for suf, v in vals.items():
                fmt = f"{v:.2f}" if suf in ("", "dl", "db") else f"{v:.1f}"
                macros.append(f"\\newcommand{{\\{m}{suf}}}{{{fmt}}}")
    # the published throughput model: its parameters, the refit lambda and the work-index sensitivity
    bb = _json(HP / "backbone.json")["surveys"]
    import numpy as np

    css = np.array([s["measured"]["css_mm"] for s in bb], float)
    f80 = np.array([s["measured"]["f80_mm"] for s in bb], float)
    q = np.array([s["measured"]["feed_tph"] for s in bb], float)
    r = uq.rocha_throughput(css, f80, q)
    lo_wi, hi_wi = (uq.rocha_throughput(css, f80, q, w) for w in uq.WI_BOUNDS)
    from pipeline.hp500.loo import mape, r2

    macros += [f"\\newcommand{{\\rochaLamLo}}{{{r['lam_fold'].min():.3f}}}",
               f"\\newcommand{{\\rochaLamHi}}{{{r['lam_fold'].max():.3f}}}",
               f"\\newcommand{{\\rochaLamAll}}{{{r['lam_all']:.3f}}}",
               f"\\newcommand{{\\rochaRsq}}{{{r2(q, r['published']):.3f}}}",
               f"\\newcommand{{\\rochaTen}}{{{r['published'][9]:.0f}}}",
               f"\\newcommand{{\\rochaWiLo}}{{{mape(q, lo_wi['published']):.2f}}}",
               f"\\newcommand{{\\rochaWiHi}}{{{mape(q, hi_wi['published']):.2f}}}"]
    write("numbers-uq", "\n".join(macros))


def tab_pairs() -> None:
    """The paired difference of every two predictors on each target (figures/heldout_uq.py ``pairwise``), drawn on the
    resamples of tab-uncertainty: one lower-triangular matrix per target, each cell the 95 % interval of the row's MAPE minus
    the column's, in bold where it excludes zero; with a macro per ordered pair (\\uq<Q|P>p<row><column>, lo, hi)."""
    import heldout_uq as uq

    pairs = uq.pairwise(uq.heldout_errors())
    macros = []

    def get(t: str, a: str, b: str) -> dict:
        if (a, b) in pairs[t]:
            return pairs[t][(a, b)]
        r = pairs[t][(b, a)]
        return {"d": -r["d"], "lo": -r["hi"], "hi": -r["lo"]}

    blocks = []
    for t, tl, title in (("tph", "Q", "Throughput"), ("kW", "P", "Power")):
        keys = [k for k in UQ_ROWS if any(k in p for p in pairs[t])]
        names = UQ_ROWS
        for a in keys:
            for b in keys:
                if a != b:
                    r = get(t, a, b)
                    m = "uq" + tl + "p" + UQ_MACRO[a] + UQ_MACRO[b]
                    macros += [f"\\newcommand{{\\{m}}}{{{r['d']:+.2f}}}", f"\\newcommand{{\\{m}lo}}{{{r['lo']:+.1f}}}",
                               f"\\newcommand{{\\{m}hi}}{{{r['hi']:+.1f}}}"]
        n = len(keys)
        lines = [r"\multicolumn{1}{@{}l}{\textit{" + title + ": row minus column}}" + "".join(
            f" & {j + 1}" for j in range(n - 1)) + r" \\", r"\midrule"]
        for i in range(n):
            row = [f"{i + 1}~{names[keys[i]]}"]
            for j in range(n - 1):
                if j >= i:
                    row.append("")
                    continue
                r = get(t, keys[i], keys[j])
                cell = f"[${r['lo']:+.1f}$, ${r['hi']:+.1f}$]"
                if r["lo"] > 0 or r["hi"] < 0:
                    cell = f"[$\\mathbf{{{r['lo']:+.1f}}}$, $\\mathbf{{{r['hi']:+.1f}}}$]"
                row.append(cell)
            lines.append(" & ".join(row) + r" \\")
        blocks.append((n, lines))
    ncol = max(n for n, _ in blocks) - 1
    body = [r"\begin{tabular}{@{}l " + "c" * ncol + "@{}}", r"\toprule"]
    for k, (_, lines) in enumerate(blocks):
        if k:
            body.append(r"\midrule")
        body += lines
    body += [r"\bottomrule", r"\end{tabular}"]
    write("tab-pairs", "\n".join(body))
    write("numbers-pairs", "\n".join(macros))


# the methods of hp500-comparison by their names in the report, and the macro stem of each (the document's ids are data keys)
CMP_NAME = {"M0_backbone": "Calibrated backbone", "M1_residual": "Backbone with bounded residual",
            "M2_freeform": "Free-form fit on CSS and $f_{80}$", "B_lin": "Setting-only line",
            "Morrell": "Morrell, through the origin", "Morrell_noload": "Morrell with a no-load term",
            "constant_mean": "Constant mean", "M1_label_shuffle": "Label-shuffle control",
            "crusherbayes": "CrusherBayes (predictive mean)"}
CMP_MACRO = {"M0_backbone": "Bb", "M1_residual": "Res", "M2_freeform": "Free", "B_lin": "Line", "Morrell": "Mor",
             "Morrell_noload": "Mornl", "constant_mean": "Mean", "M1_label_shuffle": "Shuf", "crusherbayes": "Cb"}


def tab_comparison() -> None:
    """The paired comparison of the held-out methods against the recommended one (data/derived/hp500/comparison.json,
    contract hp500-comparison): per target the recommended method, then every method with per-survey predictions by its
    mean paired difference, with the 95 % interval (bold where it excludes zero), the wins and p_better; with the macros the
    text cites (\\cmp<Q|P><method>, Mape, Lo, Hi, Wins, Pb; \\cmp<Q|P>Rec and Run, the names of the recommended method and of
    the runner-up)."""
    doc = _json(HP / "comparison.json")
    boot = doc["bootstrap"]
    macros = [f"\\newcommand{{\\cmpB}}{{{boot['resamples']:,}}}".replace(",", "{,}"),
              f"\\newcommand{{\\cmpSeed}}{{{boot['seed']}}}", f"\\newcommand{{\\cmpN}}{{{doc['n']}}}",
              f"\\newcommand{{\\cmpQlo}}{{{boot['quantiles'][0]}}}", f"\\newcommand{{\\cmpQhi}}{{{boot['quantiles'][1]}}}",
              f"\\newcommand{{\\cmpCbIncluded}}{{{'yes' if doc['crusherbayes']['included'] else 'no'}}}"]
    lines = []
    for t, tl, title in (("tph", "Q", "Throughput"), ("kW", "P", "Power")):
        block = doc["targets"][t]
        mape = {m["id"]: m["mape_pct"] for m in block["methods"]}
        rec, run = block["recommended"], block["runner_up"]
        bare = lambda k: CMP_NAME[k].replace(" (predictive mean)", "")  # noqa: E731
        macros += [f"\\newcommand{{\\cmp{tl}Rec}}{{{bare(rec)}}}", f"\\newcommand{{\\cmp{tl}Run}}{{{bare(run)}}}"]
        for m in block["methods"]:
            macros.append(f"\\newcommand{{\\cmp{tl}{CMP_MACRO[m['id']]}Mape}}{{{m['mape_pct']:.2f}}}")
        if lines:
            lines.append(r"\midrule")
        lines.append(r"\multicolumn{6}{@{}l}{\textit{" + title + ": every method minus " + bare(rec).lower().replace(
            "crusherbayes", "CrusherBayes") + r", the recommended method}} \\")
        lines.append(r"\midrule")
        lines.append(" & ".join([CMP_NAME[rec] + " (recommended)", num(mape[rec]), DASH, DASH, DASH, DASH]) + r" \\")
        for p in sorted(block["paired"], key=lambda r: r["mean_diff_pts"]):
            k = p["method"]
            lo, hi = p["ci95"]
            cell = f"[${lo:+.2f}$, ${hi:+.2f}$]"
            if lo > 0 or hi < 0:
                cell = f"[$\\mathbf{{{lo:+.2f}}}$, $\\mathbf{{{hi:+.2f}}}$]"
            name = CMP_NAME[k] + (" (runner-up)" if k == run else "")
            lines.append(" & ".join([name, num(mape[k]), f"${p['mean_diff_pts']:+.2f}$", cell,
                                     f"{p['wins']} of {doc['n']}", num(p["p_better"])]) + r" \\")
            m = f"cmp{tl}{CMP_MACRO[k]}"
            macros += [f"\\newcommand{{\\{m}}}{{{p['mean_diff_pts']:.2f}}}", f"\\newcommand{{\\{m}Lo}}{{{lo:.2f}}}",
                       f"\\newcommand{{\\{m}Hi}}{{{hi:.2f}}}", f"\\newcommand{{\\{m}Wins}}{{{p['wins']}}}",
                       f"\\newcommand{{\\{m}Pb}}{{{p['p_better']:.2f}}}"]
        paired_ids = {p["method"] for p in block["paired"]}
        for m in block["methods"]:
            if m["id"] != rec and m["id"] not in paired_ids:
                lines.append(" & ".join([CMP_NAME[m["id"]] + " (no per-survey predictions)", num(m["mape_pct"]), DASH, DASH,
                                         DASH, DASH]) + r" \\")
    # the document against the report's own bootstrap (figures/heldout_uq.py, another seed): the largest difference of an
    # interval end and of a point difference over every paired row, and the surveys a halved interval would need
    import heldout_uq as uq

    pairs = uq.pairwise(uq.heldout_errors())
    # heldout_uq's prediction keys (data keys of hp500-loo's strict block) against the comparison document's method ids
    from_uq = {"M0": "M0_backbone", "M1": "M1_residual", "M2": "M2_freeform", "B_lin": "B_lin", "Morrell": "Morrell",
               "Morrell_noload": "Morrell_noload", "constant_mean": "constant_mean", "CrusherBayes": "crusherbayes"}
    to_uq = {doc_id: uq_key for uq_key, doc_id in from_uq.items()}
    worst_end, worst_point = 0.0, 0.0
    for t in ("tph", "kW"):
        block = doc["targets"][t]
        for p in block["paired"]:
            a, b = to_uq[p["method"]], to_uq[block["recommended"]]
            r = pairs[t][(a, b)] if (a, b) in pairs[t] else {"d": -pairs[t][(b, a)]["d"], "lo": -pairs[t][(b, a)]["hi"],
                                                               "hi": -pairs[t][(b, a)]["lo"]}
            worst_end = max(worst_end, abs(p["ci95"][0] - r["lo"]), abs(p["ci95"][1] - r["hi"]))
            worst_point = max(worst_point, abs(p["mean_diff_pts"] - r["d"]))
    macros += [f"\\newcommand{{\\cmpAgreeEnd}}{{{worst_end:.2f}}}", f"\\newcommand{{\\cmpAgreePoint}}{{{worst_point:.3f}}}"]
    # surveys at which the interval on power of the runner-up and of CrusherBayes would exclude zero if the per-survey
    # differences kept their spread: a distance from the point difference to an interval end shrinks as sqrt(N_s / N), so the
    # end that must cross zero, the lower one, reaches it at N = N_s ((d - lo) / d)^2; the symmetric half-width (hi - lo) / 2
    # in place of d - lo gives N = N_s ((hi - lo) / 2d)^2. The text gives the two as a range (lower to upper).
    for t, tl in (("kW", "P"),):
        block = doc["targets"][t]
        for p in block["paired"]:
            if p["method"] in ("M2_freeform", "crusherbayes"):
                d, lo, hi = p["mean_diff_pts"], p["ci95"][0], p["ci95"][1]
                by_lower = doc["n"] * ((d - lo) / d) ** 2
                by_half = doc["n"] * ((hi - lo) / 2 / d) ** 2
                name = CMP_MACRO[p["method"]]
                macros += [f"\\newcommand{{\\cmp{tl}{name}NeedLower}}{{{by_lower:.0f}}}",
                           f"\\newcommand{{\\cmp{tl}{name}NeedHalf}}{{{by_half:.0f}}}",
                           f"\\newcommand{{\\cmp{tl}{name}NeedLo}}{{{min(by_lower, by_half):.0f}}}",
                           f"\\newcommand{{\\cmp{tl}{name}NeedHi}}{{{max(by_lower, by_half):.0f}}}"]
    head = ["Method", r"MAPE (\%)", "Mean $\\bar d$ (points)", r"95\% interval", "Wins", "$p_{\\mathrm{better}}$"]
    body = [r"\begin{tabular}{@{}l r r c r r@{}}", r"\toprule", " & ".join(head) + r" \\", r"\midrule"] + lines + [
        r"\bottomrule", r"\end{tabular}"]
    write("tab-comparison", "\n".join(body))
    write("numbers-comparison", "\n".join(macros))


def numbers_drift() -> None:
    """The drift response of survey 1 (case HP500-01, calibrated lane) from the canonical engine, as the App draws it: the
    target by the one rule of the App and the story (the case's P80 plus 10 percent), the opening at which P80 reaches it
    (css_at_p80_target, ceiling at the top of the class's training range), the secant over that opening, the local slope at
    the current setting (the central difference of p80PerMm, h = max(0.25, 0.01 CSS)), and the cause of the bend: the setting
    at which the escape size K1 = 0.23 CSS + 0.30 F80 of the calibrated classification crosses the mid-size of the next class
    (and K2 the next one), with the finite-difference slopes on either side."""
    from pipeline.model.crusher import evaluate
    from pipeline.model.crusher.campaign import css_at_p80_target
    from pipeline.model.crusher.classification import hp500_params
    from pipeline.model.crusher.types import Operating

    op = Operating(**_json(DER / "manifests" / "HP500-01.json")["params"])
    ceil = RANGES[op.machine]["css_mm"][1]
    r0 = evaluate(op)

    def p80(css: float) -> float:
        return evaluate(Operating(**{**op.__dict__, "css_mm": css})).p80

    target = 1.1 * r0.p80
    s_star = css_at_p80_target(op, target, ceil)
    opening = s_star - op.css_mm
    secant = (p80(s_star) - r0.p80) / opening
    h = max(0.25, 0.01 * op.css_mm)
    local = (p80(op.css_mm + h) - p80(op.css_mm - h)) / (2 * h)
    f80 = r0.f80
    mids = list(r0.feed.mid_mm)
    k0 = hp500_params(op.css_mm, f80)
    m1 = min(m for m in mids if m > k0.k1)          # the class mid-size K1 reaches first as the setting opens
    m2 = min(m for m in mids if m > k0.k2)          # and K2
    s1 = (m1 - 0.3 * f80) / 0.23
    s2 = (m2 - 12.0 - 0.4 * f80) / 0.55

    def fd(a: float, b: float) -> float:
        return (p80(b) - p80(a)) / (b - a)

    below, above = fd(s1 - 0.026, s1 - 0.006), fd(s1 + 0.006, s1 + 0.026)
    k2_below, k2_above = fd(s2 - 0.026, s2 - 0.006), fd(s2 + 0.006, s2 + 0.026)
    room = ceil - op.css_mm
    j = mids.index(m1)
    edge_hi, edge_lo = r0.feed.edges_mm[j], r0.feed.edges_mm[j + 1]   # the sieves that bound the class (coarse to fine)
    write("numbers-drift", "\n".join([
        f"\\newcommand{{\\drEdgeHi}}{{{edge_hi:.2f}}}", f"\\newcommand{{\\drEdgeLo}}{{{edge_lo:.2f}}}",
        f"\\newcommand{{\\drSoneGap}}{{{s1 - op.css_mm:.2f}}}",
        f"\\newcommand{{\\drCss}}{{{op.css_mm:.0f}}}", f"\\newcommand{{\\drPnow}}{{{r0.p80:.3f}}}",
        f"\\newcommand{{\\drFeighty}}{{{f80:.2f}}}", f"\\newcommand{{\\drTarget}}{{{target:.2f}}}",
        f"\\newcommand{{\\drTargetHead}}{{{target:.3g}}}", f"\\newcommand{{\\drSstar}}{{{s_star:.3f}}}",
        f"\\newcommand{{\\drOpen}}{{{opening:.3f}}}", f"\\newcommand{{\\drOpenHead}}{{{opening:.3g}}}",
        f"\\newcommand{{\\drCeil}}{{{ceil:.0f}}}", f"\\newcommand{{\\drRoom}}{{{room:.0f}}}",
        f"\\newcommand{{\\drShare}}{{{opening / room:.2f}}}", f"\\newcommand{{\\drRise}}{{{target - r0.p80:.3f}}}",
        f"\\newcommand{{\\drSecant}}{{{secant:.3f}}}", f"\\newcommand{{\\drLocal}}{{{local:.3f}}}",
        f"\\newcommand{{\\drH}}{{{h:.2f}}}", f"\\newcommand{{\\drRatio}}{{{local / secant:.2f}}}",
        f"\\newcommand{{\\drLinOpen}}{{{(target - r0.p80) / local:.2f}}}",
        f"\\newcommand{{\\drKoneNow}}{{{k0.k1:.3f}}}", f"\\newcommand{{\\drMidOne}}{{{m1:.3f}}}",
        f"\\newcommand{{\\drSone}}{{{s1:.3f}}}", f"\\newcommand{{\\drBelow}}{{{below:.3f}}}",
        f"\\newcommand{{\\drAbove}}{{{above:.3f}}}", f"\\newcommand{{\\drKtwoNow}}{{{k0.k2:.3f}}}",
        f"\\newcommand{{\\drMidTwo}}{{{m2:.3f}}}", f"\\newcommand{{\\drStwo}}{{{s2:.3f}}}",
        f"\\newcommand{{\\drKtwoBelow}}{{{k2_below:.4f}}}", f"\\newcommand{{\\drKtwoAbove}}{{{k2_above:.4f}}}",
    ]))


RESOURCE_ROWS = [("bake", r"Bake (\texttt{run.py all}: 27 cases, the four HP500 documents, index, readiness)", "workstation"),
                 ("hp500", r"HP500 step alone (\texttt{run.py hp500}: backbone, CrusherCal, the CrusherBayes sampler, the paired comparison)", "workstation"),
                 ("dem", r"Particle document (\texttt{run.py dem}: the document and its replay files rebuilt from the stored runs)", "workstation"),
                 ("demruns", r"Particle runs (\texttt{run.py dem} from no stored run: the {runs} simulations, {jobs} at a time)", "workstation"),
                 ("models", r"Training (\texttt{run.py models}: sweeps, two networks, export, evaluation)", "workstation, CPU"),
                 ("tests", "Python tests, the whole suite", "workstation"),
                 ("install", r"Web install (\texttt{npm ci})", "workstation, CI"),
                 ("build", r"Web build (\texttt{npm run build})", "workstation, CI"),
                 ("webtests", "Web unit tests", "workstation, CI")]


_COUNT_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


def _count_word(n: int) -> str:
    return _COUNT_WORDS.get(n, str(n))


def _jobs(stage: dict) -> int:
    """The runs at a time of the particle stage from no stored run: its --jobs argument."""
    cmd = stage["command"]
    return int(cmd[cmd.index("--jobs") + 1])


def _bytes(b: int) -> str:
    return f"{b / 1e6:.1f} MB" if b >= 1e6 else f"{b / 1e3:.0f} KB"


def _secs(s: float) -> str:
    return f"{s / 60:.1f} min" if s >= 120 else f"{s:.1f} s"


def tab_resources() -> None:
    """The measured resources of every stage, from data/resources.json (written once by measure_resources.py)."""
    doc = _json(DATA / "resources.json")
    st = {s["label"]: s for s in doc["stages"]}
    rows = []
    for label, name, where in RESOURCE_ROWS:
        if label == "demruns" and label not in st:
            continue   # a record measured without the particle runs from no stored run has no such row
        s = st[label]
        sizes = s.get("sizes", {})
        disk = next(iter(sizes.values()))["bytes"] if sizes else None
        notes = ([tex(s["note"])] if s.get("note") else []) + (
            [f"exit status {s['exit']}: the run had failing tests and is a time measurement only"] if s.get("exit") else [])
        if label == "demruns":
            name = name.replace("{runs}", _count_word(s["runs"])).replace("{jobs}", _count_word(_jobs(s)))
            if s.get("unsampled_s"):
                notes.append(f"memory sampled at intervals of {s['sample_every_s']:g} s or more from minute "
                             f"{s['unsampled_s'] / 60:.0f}, so its peak is a lower bound")
        rows.append([name + (f" ({'; '.join(notes)})" if notes else ""), f"{s['peak_bytes'] / 1e6:.0f} MB",
                     _bytes(disk) if disk is not None else "none", _secs(s["seconds"]), where])
    write("tab-resources", tabular("@{}L{0.47\\textwidth} r r r l@{}", ["Stage", "Peak memory", "Disk", "Time", "Where it runs"],
                                   rows))
    e = doc["engine"]
    write("numbers-resources", "\n".join([
        f"\\newcommand{{\\resDate}}{{{doc['measured_on']}}}", f"\\newcommand{{\\resPython}}{{{doc['host']['python']}}}",
        f"\\newcommand{{\\resThreads}}{{{doc['host']['processor_threads']}}}",
        f"\\newcommand{{\\resEngineMed}}{{{e['median_of_medians_ms']:.2f}}}", f"\\newcommand{{\\resEngineMax}}{{{e['max_median_ms']:.2f}}}",
        f"\\newcommand{{\\resBakeMin}}{{{st['bake']['seconds'] / 60:.0f}}}", f"\\newcommand{{\\resHpMin}}{{{st['hp500']['seconds'] / 60:.0f}}}",
        f"\\newcommand{{\\resModelsS}}{{{st['models']['seconds']:.0f}}}",
        f"\\newcommand{{\\resSite}}{{{doc['site']['bytes'] / 1e6:.1f}}}",
        f"\\newcommand{{\\resWasm}}{{{doc['site']['wasm_bytes'] / 1e6:.1f}}}",
        f"\\newcommand{{\\resDrift}}{{{124 * e['median_of_medians_ms'] / 1000:.2f}}}",
        f"\\newcommand{{\\resSuiteMin}}{{{st['tests']['seconds'] / 60:.0f}}}",
        f"\\newcommand{{\\resDemS}}{{{st['dem']['seconds']:.0f}}}",
    ] + ([f"\\newcommand{{\\resDemRunsHours}}{{{st['demruns']['seconds'] / 3600:.1f}}}",
          f"\\newcommand{{\\resDemRunsPeak}}{{{st['demruns']['peak_bytes'] / 1e6:.0f}}}",
          f"\\newcommand{{\\resDemRunsCount}}{{{_count_word(st['demruns']['runs'])}}}",
          f"\\newcommand{{\\resDemRunsJobs}}{{{_count_word(_jobs(st['demruns']))}}}",
          f"\\newcommand{{\\resDemRunsEvery}}{{{st['demruns'].get('sample_every_s', 0):g}}}",
          f"\\newcommand{{\\resDemRunsUnsampledMin}}{{{st['demruns'].get('unsampled_s', 0) / 60:.0f}}}"]
         if "demruns" in st else [])))


def numbers_fits() -> None:
    """Per-fold refits of the calibrated backbone that the documents do not store (the capacity base Q_T and the power
    form (zeta, P_n)), and the gap between the grid F80 and the measured f80 that the calibrated relations are fed."""
    import numpy as np
    from pipeline.hp500 import loo as L

    bb = _json(HP / "backbone.json")["surveys"]
    q = np.array([s["measured"]["feed_tph"] for s in bb], float)
    p = np.array([s["measured"]["power_kw"] for s in bb], float)
    shape = np.array([s["backbone"]["throughput_tph"] for s in bb], float) / 647.0
    pd_ = np.array([s["backbone"]["bond_power_kw"] for s in bb], float)
    f80 = np.array([s["measured"]["f80_mm"] for s in bb], float)
    grid = np.array([s["backbone"]["f80_model_mm"] for s in bb], float)
    n = q.size
    qt = np.array([L.fit_capacity_base(shape, q, L.fold_indices(n, i, False)) for i in range(n)])
    pf = np.array([L.fit_power_form(pd_, p, L.fold_indices(n, i, False)) for i in range(n)])
    gap = f80 - grid
    k = int(np.argmax(np.abs(gap)))
    write("numbers-fits", "\n".join([
        f"\\newcommand{{\\qtFoldLo}}{{{qt.min():.1f}}}", f"\\newcommand{{\\qtFoldHi}}{{{qt.max():.1f}}}",
        f"\\newcommand{{\\qtAll}}{{{L.fit_capacity_base(shape, q, np.arange(n)):.1f}}}",
        f"\\newcommand{{\\zetaFoldLo}}{{{pf[:, 0].min():.2f}}}", f"\\newcommand{{\\zetaFoldHi}}{{{pf[:, 0].max():.2f}}}",
        f"\\newcommand{{\\pnFoldLo}}{{{pf[:, 1].min():.0f}}}", f"\\newcommand{{\\pnFoldHi}}{{{pf[:, 1].max():.0f}}}",
        f"\\newcommand{{\\gridGapSurvey}}{{{k + 1}}}", f"\\newcommand{{\\gridGapGrid}}{{{grid[k]:.2f}}}",
        f"\\newcommand{{\\gridGapMeas}}{{{f80[k]:.0f}}}", f"\\newcommand{{\\gridGap}}{{{gap[k]:.1f}}}",
        f"\\newcommand{{\\gridGapKone}}{{{0.30 * gap[k]:.1f}}}", f"\\newcommand{{\\gridGapKtwo}}{{{0.40 * gap[k]:.1f}}}",
        f"\\newcommand{{\\gridGapTten}}{{{0.23 * gap[k]:.1f}}}",
        f"\\newcommand{{\\gridGapCount}}{{{int(np.sum(np.abs(gap) > 0.5))}}}",
    ]))


def numbers_ranking() -> None:
    """The throughput backbone's figures by what was fitted where, and the two throughput predictors that the paired
    comparison does not rank. The engine at its shipped constants (``tph_parity``: the base-case capacity HP500_QREF of a
    Bruno simulation, nothing fitted to the surveys) and the capacity base fitted on all ten surveys (the leaky fold, the
    in-sample figure) are kept apart. The engine at its shipped constants and the published model of Rocha et al. are paired
    with CrusherBayes (CrusherBayes minus the predictor) on the resamples of ``hp500-comparison``, which are those of the
    CrusherBayes manuscript (its seed, its number of resamples, its quantiles)."""
    import heldout_uq as uq
    import numpy as np

    lo = _json(HP / "loo.json")
    cmp_ = _json(HP / "comparison.json")
    cb = _json(HP / "crusherbayes.json")
    bb = _json(HP / "backbone.json")["surveys"]
    ship = lo["tph_parity"]["backbone"]
    leaky = lo["loo"]["tph"]["leaky"]["M0_backbone"]
    strict = lo["loo"]["tph"]["strict"]
    per = lo["tph_parity"]["per_survey"]
    meas = np.array([r["measured"] for r in per], float)
    pred_ship = np.array([r["backbone"] for r in per], float)
    k = int(np.argmax(np.abs(pred_ship - meas) / meas))
    css = np.array([s["measured"]["css_mm"] for s in bb], float)
    f80 = np.array([s["measured"]["f80_mm"] for s in bb], float)
    assert np.array_equal(meas, np.array(lo["loo"]["tph"]["measured"], float))
    slope = float(np.polyfit(css, meas, 1)[0])
    boot = cmp_["bootstrap"]
    n = meas.size
    idx = np.random.default_rng(boot["seed"]).integers(0, n, size=(boot["resamples"], n))
    a_cb = uq.ape(meas, np.array(cb["loo"]["tph"]["pred_mean"], float))
    pairs = {}
    for name, pred in (("Ship", pred_ship), ("Rocha", uq.rocha_throughput(css, f80, meas)["published"])):
        d = a_cb - uq.ape(meas, pred)
        s = d[idx].mean(axis=1)
        q_lo, q_hi = np.percentile(s, boot["quantiles"])
        pairs[name] = (float(d.mean()), float(q_lo), float(q_hi))
    ranked = {m["id"] for m in cmp_["targets"]["tph"]["methods"] if not m["control"]}
    assert "crusherbayes" in ranked and cmp_["targets"]["tph"]["recommended"] == "crusherbayes"
    lines = [
        f"\\newcommand{{\\qtShip}}{{{HP500_QREF:.0f}}}",
        f"\\newcommand{{\\bbShipMape}}{{{ship['mape_pct']:.2f}}}",
        f"\\newcommand{{\\bbShipRsq}}{{{ship['r2']:.3f}}}",
        f"\\newcommand{{\\bbShipMaxdev}}{{{ship['maxdev_pct']:.2f}}}",
        f"\\newcommand{{\\bbShipMaxdevSurvey}}{{{per[k]['n']}}}",
        f"\\newcommand{{\\bbShipMaxdevMeas}}{{{meas[k]:.0f}}}",
        f"\\newcommand{{\\bbLeakyMape}}{{{leaky['mape_pct']:.2f}}}",
        f"\\newcommand{{\\bbLeakyGap}}{{{strict['M0_backbone']['mape_pct'] - leaky['mape_pct']:.2f}}}",
        f"\\newcommand{{\\bbNestedCovN}}{{{int(sum(strict['uq']['nested_covered']))}}}",
        f"\\newcommand{{\\bbBandPct}}{{{100 * strict['uq']['nominal_coverage']:.0f}}}",
        f"\\newcommand{{\\uqLevelPct}}{{{100 * uq.LEVEL:.0f}}}",
        f"\\newcommand{{\\lineSlopeQ}}{{{slope:.0f}}}",
        f"\\newcommand{{\\rankN}}{{{len(ranked)}}}",
    ]
    for name, (d, q_lo, q_hi) in pairs.items():
        lines += [f"\\newcommand{{\\rank{name}D}}{{{d:+.2f}}}", f"\\newcommand{{\\rank{name}Lo}}{{{q_lo:+.2f}}}",
                  f"\\newcommand{{\\rank{name}Hi}}{{{q_hi:+.2f}}}"]
    write("numbers-ranking", "\n".join(lines))


def tab_band() -> None:
    loo = _json(HP / "loo.json")["loo"]
    rows = []
    for i in range(10):
        row = [str(i + 1)]
        for t in ("tph", "kW"):
            meas = loo[t]["measured"][i]
            pred = loo[t]["strict"]["pred"]["M0"][i]
            uq = loo[t]["strict"]["uq"]
            row += [num(meas - pred, 1), num(uq["nested_sigma"][i], 1), num(1.2816 * uq["nested_sigma"][i], 1),
                    "yes" if uq["nested_covered"][i] else "no"]
        rows.append(row)
    groups = (r" & \multicolumn{4}{c}{Throughput (t/h)} & \multicolumn{4}{c}{Power (kW)} \\"
              r" \cmidrule(lr){2-5}\cmidrule(lr){6-9}")
    head = ["Survey", "Residual", "$\\sigma_{-i}$", "Half-width", "Inside", "Residual", "$\\sigma_{-i}$", "Half-width",
            "Inside"]
    write("tab-band", tabular("@{}r rrrl rrrl@{}", head, rows, groups))
    # the range of the nested half-width of the throughput band, in t/h and in percent of the mean measured throughput
    q = loo["tph"]
    half = [1.2816 * s for s in q["strict"]["uq"]["nested_sigma"]]
    mean_q = sum(q["measured"]) / len(q["measured"])
    write("numbers-band", "\n".join([
        f"\\newcommand{{\\bandQlo}}{{{min(half):.1f}}}", f"\\newcommand{{\\bandQhi}}{{{max(half):.1f}}}",
        f"\\newcommand{{\\bandQrelLo}}{{{100 * min(half) / mean_q:.1f}}}",
        f"\\newcommand{{\\bandQrelHi}}{{{100 * max(half) / mean_q:.1f}}}"]))


def tab_morrell() -> None:
    mf = _json(HP / "loo.json")["loo"]["kW"]["strict"]["morrell_fit"]
    rows = [[str(i + 1), num(mf["m_ic_kwh_t"][i], 3), num(mf["m_ic_noload_kwh_t"][i], 3), num(mf["no_load_kw"][i], 1),
             "yes" if mf["noload_variant_m_ic_positive"][i] else "no"] for i in range(10)]
    head = ["Held-out survey", "$M_{ic}$, origin (kWh/t)", "$M_{ic}$, no-load (kWh/t)", "$P_{noload}$ (kW)",
            "$M_{ic}>0$ (no-load)"]
    write("tab-morrell", tabular("@{}r rrrl@{}", head, rows))


# ------------------------------------------------------------------------------------------------------------------------
# CrusherBayes
# ------------------------------------------------------------------------------------------------------------------------
NAMES = {"q_ref_tph": r"$Q_T$, capacity base", "wi_kwh_t": r"$W_i$, blend work index", "zeta": r"$\zeta$, power slope",
         "pn_kw": r"$P_n$, no-load power", "k1_scale": r"$s_1$, multiplier of $K_1$", "k2_scale": r"$s_2$, multiplier of $K_2$",
         "k3": r"$K_3$, classification exponent", "t10_shift_pct": r"$\Delta t_{10}$, shift of the constant 64",
         "sigma_tph": r"$\sigma_Q$, throughput noise", "sigma_kW": r"$\sigma_P$, power noise",
         "discrepancy_tph_constant": r"$d_{Q0}$, throughput constant", "discrepancy_tph_css": r"$d_{Q1}$, throughput slope on CSS",
         "discrepancy_tph_f80": r"$d_{Q2}$, throughput slope on $f_{80}$",
         "discrepancy_kW_constant": r"$d_{P0}$, power constant", "discrepancy_kW_css": r"$d_{P1}$, power slope on CSS",
         "discrepancy_kW_f80": r"$d_{P2}$, power slope on $f_{80}$"}
UNIT = {"-": "--", "t10 percentage points": "points"}


def tab_priors() -> None:
    cb = _json(HP / "crusherbayes.json")
    rows = []
    for p in cb["priors"]:
        scale = "log" if p["log"] else "linear"
        lo, hi = p["lo"], p["hi"]
        rows.append([NAMES[p["name"]], tex(UNIT.get(p["unit"], p["unit"])), num(p["nominal"], 2), scale, num(p["sd"], 2),
                     f"$[{lo:.3f},\\ {hi:.3f}]$"])
    head = ["Scalar", "Unit", "Nominal", "Scale", "Prior sd", "Truncation (on the scale)"]
    write("tab-priors", tabular("@{}l l r l r l@{}", head, rows))


def tab_contraction() -> None:
    cb = _json(HP / "crusherbayes.json")
    rows = []
    for r in cb["contraction"]:
        rows.append([NAMES[r["name"]], tex(UNIT.get(r["unit"], r["unit"])), num(r["nominal"], 2), num(r["prior_sd"], 2),
                     num(r["posterior_mean"], 2), num(r["posterior_sd"], 2), num(r["contraction"], 3)])
    head = ["Parameter", "Unit", "Prior centre", "Prior sd", "Posterior mean", "Posterior sd", "Contraction"]
    write("tab-contraction", tabular("@{}l l rrrrr@{}", head, rows))


def tab_convergence() -> None:
    cb = _json(HP / "crusherbayes.json")
    rows = []
    for f in cb["convergence"]["folds"]:
        rows.append([tex(f["fold"]) if f["fold"] != "all" else "all ten", num(f["tau_max"], 1), str(f["post_burn_steps"]),
                     num(f["chain_over_tau"], 1), num(f["acceptance_fraction"], 3), str(f["samples"]),
                     "yes" if f["converged"] else "no"])
    head = ["Posterior (held-out survey)", r"$\hat\tau_{\max}$ (steps)", "Post-burn steps", r"Steps$/\hat\tau_{\max}$",
            "Acceptance", "Retained samples", "Converged"]
    write("tab-convergence", tabular("@{}l rrrrrl@{}", head, rows))


def tab_adoption() -> None:
    k = _json(HP / "crusherbayes.json")["kill_criterion"]
    rows = [
        ["Power MAPE against the setting-only line (points)", num(k["power_mape_pct"]), num(k["power_mape_blin_pct"]),
         num(k["power_gain_over_blin_pts"]), f"gain $\\geq {k['margin_mape_pts']:.0f}$", "yes" if k["a_power_beats_blin_by_margin"] else "no"],
        ["Throughput MAPE against the backbone (points)", num(k["tph_mape_pct"]), num(k["tph_mape_m0_pct"]),
         num(k["tph_gain_over_m0_pts"]), f"gain $\\geq {k['margin_mape_pts']:.0f}$", "yes" if k["a_tph_beats_m0_by_margin"] else "no"],
        ["Throughput coverage of the 80\\% interval", num(k["coverage"]["tph"]), DASH, DASH,
         f"${k['coverage_band'][0]:.1f}$ to ${k['coverage_band'][1]:.1f}$", "no" if k["coverage_outside_band"]["tph"] else "yes"],
        ["Power coverage of the 80\\% interval", num(k["coverage"]["kW"]), DASH, DASH,
         f"${k['coverage_band'][0]:.1f}$ to ${k['coverage_band'][1]:.1f}$", "no" if k["coverage_outside_band"]["kW"] else "yes"],
        ["Throughput mean width (t/h) against the backbone band", num(k["mean_width"]["tph"], 1),
         num(k["mean_width_crushercal"]["tph"], 1), num(k["mean_width_crushercal"]["tph"] - k["mean_width"]["tph"], 1),
         "not wider", "no" if k["band_wider_than_crushercal"]["tph"] else "yes"],
        ["Power mean width (kW) against the backbone band", num(k["mean_width"]["kW"], 1),
         num(k["mean_width_crushercal"]["kW"], 1), num(k["mean_width_crushercal"]["kW"] - k["mean_width"]["kW"], 1),
         "not wider", "no" if k["band_wider_than_crushercal"]["kW"] else "yes"],
    ]
    head = ["Term of the adoption rule", "CrusherBayes", "Reference", "Difference", "Condition", "Met"]
    write("tab-adoption", tabular("@{}l rrr l l@{}", head, rows))


# ------------------------------------------------------------------------------------------------------------------------
# the learned models
# ------------------------------------------------------------------------------------------------------------------------
OUTPUT_NAME = {"p80_mm": "$P_{80}$", "p50_mm": "$P_{50}$", "p20_mm": "$P_{20}$", "pass_1": "passing 1 mm",
               "pass_4": "passing 4 mm", "pass_8": "passing 8 mm", "pass_16": "passing 16 mm", "pass_32": "passing 32 mm",
               "throughput_tph": "throughput", "power_kw": "power"}


def tab_surrogate() -> None:
    po = _json(DER / "model-metrics.json")["surrogate"]["per_output"]
    rows = [[OUTPUT_NAME[k], num(v["r2"], 4), num(v["mape_pct"], 3), num(v["mape_pct_int8"], 3),
             num(v["mape_pct_int8"] - v["mape_pct"], 3)] for k, v in po.items()]
    head = ["Output", "$R^2$ (float32)", "MAPE float32 (\\%)", "MAPE int8 (\\%)", "Difference (points)"]
    write("tab-surrogate", tabular("@{}l rrrr@{}", head, rows))


def tab_anomaly() -> None:
    a = _json(DER / "model-metrics.json")["anomaly"]
    ae = _json(DER / "models" / "psd-ae.json")
    rows = [["False-alarm rate on the held-out draw", num(a["false_alarm_rate"], 4), num(a["envelope_false_alarm_rate"], 4)],
            ["Detection rate on planted off-manifold points", num(a["detection_rate"], 4), num(a["envelope_detection_rate"], 4)],
            ["Points scored (held-out, planted)", f"${a['n_heldout']}$, ${a['n_planted']}$", f"${a['n_heldout']}$, ${a['n_planted']}$"],
            ["Alarm threshold (99th percentile of training scores)", num(ae["threshold_p99"], 5), DASH],
            ["Mean training reconstruction score", num(ae["train_recon_mean"], 5), DASH]]
    write("tab-anomaly", tabular("@{}l rr@{}", ["Quantity", "Autoencoder", "Envelope check"], rows))


# ------------------------------------------------------------------------------------------------------------------------
# the data contracts
# ------------------------------------------------------------------------------------------------------------------------
def catalog_rows() -> list[dict]:
    lines = (ROOT / "docs" / "contracts" / "catalog.md").read_text(encoding="utf-8").splitlines()
    head, out = None, []
    for line in lines:
        if not line.lstrip().startswith("|"):
            if head and out:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[:2] == ["id", "version"]:
            head = cells
            continue
        if head and not set(cells[0]) <= set("-: "):
            out.append(dict(zip(head, cells)))
    return out


def tab_contracts() -> None:
    rows = []
    for r in catalog_rows():
        owner = r["owner"].replace("data-pipeline/pipeline/", "pipeline/")
        schema = Path(r["schema file"]).name
        rows.append([r"\texttt{" + tex(r["id"]) + "}", tex(r["version"]), r"\texttt{" + tex(owner) + "}",
                     r"\texttt{" + tex(schema) + "}", tex(r["status"])])
    head = ["Contract", "Version", "Producer (owner)", "Schema file", "Status"]
    write("tab-contracts", tabular("@{}l l L{0.29\\textwidth} L{0.30\\textwidth} l@{}", head, rows))
    # the version of every contract as the catalog states it, so the text never types one: \cver{<id>}
    macros = [r"\expandafter\def\csname cv@" + r["id"] + r"\endcsname{" + r["version"] + "}" for r in catalog_rows()]
    macros.append(r"\newcommand{\cver}[1]{\ifcsname cv@#1\endcsname\csname cv@#1\endcsname\else"
                  r"\errmessage{no contract #1 in the catalog}\fi}")
    # the counts the text states in words: contracts in the catalog, readiness rows and the rows available in the build
    words = dict(enumerate(("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
                                "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
                                "twenty-one", "twenty-two", "twenty-three", "twenty-four", "twenty-five")))
    ready = _json(DER / "readiness.json")["contracts"]
    avail = sum(1 for c in ready if c["state"] == "available")
    macros += [f"\\newcommand{{\\ncontracts}}{{{words[len(catalog_rows())]}}}",
               f"\\newcommand{{\\nreadyrows}}{{{words[len(ready)]}}}",
               f"\\newcommand{{\\nreadyavail}}{{{words[avail]}}}"]
    write("numbers-contracts", "\n".join(macros))


def _def_of(v: dict, defs: dict) -> dict | None:
    """The definition a local ``$ref`` names, or None."""
    return defs.get(v["$ref"].split("/")[-1]) if "$ref" in v else None


def _alternatives(v: dict) -> list[dict]:
    """The alternatives of a ``oneOf`` or ``anyOf``, the null one last."""
    alts = [a for a in (v.get("oneOf") or v.get("anyOf") or []) if isinstance(a, dict)]
    return sorted(alts, key=lambda a: a.get("type") == "null")


def _type_of(v: dict, defs: dict) -> str:
    d = _def_of(v, defs)
    if d is not None:
        return _type_of(d, defs)
    if "$ref" in v:
        return v["$ref"].split("/")[-1]
    alts = _alternatives(v)
    if alts:
        return " or ".join(dict.fromkeys(_type_of(a, defs) for a in alts))
    for m in v.get("allOf", []):
        if isinstance(m, dict) and ("$ref" in m or "type" in m):
            return _type_of(m, defs)
    if "const" in v:
        return "const"
    if "enum" in v:
        return "enum"
    t = v.get("type", "any")
    if isinstance(t, list):
        t = " or ".join(t)
    if t == "array" and isinstance(v.get("items"), dict):
        return f"array of {_type_of(v['items'], defs)}"
    if t == "array" and isinstance(v.get("prefixItems"), list) and v["prefixItems"]:
        inner = " or ".join(dict.fromkeys(_type_of(p, defs) for p in v["prefixItems"]))
        return f"array of {inner}"
    return t


def _range_of(v: dict, defs: dict) -> str:
    d = _def_of(v, defs)
    if d is not None:
        return _range_of(d, defs)
    alts = _alternatives(v)
    if alts:
        return " or ".join(r for r in (_range_of(a, defs) for a in alts) if r)
    parts = []
    if "const" in v:
        parts.append(chr(0) + str(v["const"]) + chr(1))
    if "enum" in v:
        parts.append(", ".join("null" if e is None else str(e) for e in v["enum"]))
    for key, sym in (("minimum", ">="), ("exclusiveMinimum", ">"), ("maximum", "<="), ("exclusiveMaximum", "<")):
        if key in v:
            parts.append(f"{sym} {v[key]}")
    if "minItems" in v or "maxItems" in v:
        lo, hi = v.get("minItems"), v.get("maxItems")
        if hi is None and v.get("items") is False and isinstance(v.get("prefixItems"), list):
            hi = len(v["prefixItems"])   # no item past the prefix: the prefix length is the maximum
        if lo is not None and hi is not None and lo == hi:
            parts.append(f"exactly {lo} items")
        elif hi is None:
            parts.append(f"at least {lo} items")
        elif lo is None:
            parts.append(f"at most {hi} items")
        else:
            parts.append(f"{lo} to {hi} items")
    if "pattern" in v:
        parts.append("pattern " + chr(0) + v["pattern"] + chr(1))
    items = v.get("items")
    if isinstance(items, dict) and not parts:
        sub = _range_of(items, defs)
        if sub:
            parts.append("items " + sub)
    return "; ".join(parts)


def tt_name(name: str) -> str:
    """A name in typewriter type that may break after a hyphen or a dot: a typewriter word does not hyphenate, so a long
    contract or file name otherwise leaves the line before it loose."""
    return r"\texttt{" + tex(name).replace("-", r"-\allowbreak{}").replace(".", r".\allowbreak{}") + "}"


def breakable(text: str) -> str:
    """A break point between the characters of a pattern marked by chr(0) and chr(1) (a regular expression has no spaces)."""
    def split(m: re.Match) -> str:
        toks = re.findall(r"\\[a-zA-Z]+\{\}|\\.|.", m.group(1))
        return r"\allowbreak{}".join(toks)
    return re.sub(chr(0) + "(.*?)" + chr(1), split, text)


def _record(v: dict, defs: dict, chain: tuple[str, ...]) -> tuple[dict, set, str, tuple[str, ...]] | None:
    """The fields of a record schema ``v``, their required set and the separator of the path to them: ``.`` for an object
    with properties, ``[].`` for an array whose items are one, ``.<key>.`` for a map (additionalProperties or
    patternProperties) whose values are one. A ``$ref``, the ``allOf`` members that name fields and a single non-null
    ``oneOf``/``anyOf`` alternative are followed; None for a leaf. ``chain`` holds the definitions already entered, so a
    recursive schema stops."""
    if "$ref" in v:
        name = v["$ref"].split("/")[-1]
        d = defs.get(name)
        if d is None or name in chain:
            return None
        return _record(d, defs, chain + (name,))
    alts = [a for a in _alternatives(v) if a.get("type") != "null"]
    if len(alts) == 1:
        return _record(alts[0], defs, chain)
    if len(alts) > 1:   # several record alternatives: the union of their fields, required where every alternative requires
        subs = [_record(a, defs, chain) for a in alts]
        if all(sub is not None and sub[2] == "." for sub in subs):
            merged: dict = {}
            for sub in subs:
                for k, f in sub[0].items():
                    if k not in merged:
                        merged[k] = f
                    elif f != merged[k]:   # a field in several alternatives with different schemas: one of them
                        prev = merged[k]["oneOf"] if "oneOf" in merged[k] and "type" not in merged[k] else [merged[k]]
                        desc = next((g["description"] for g in [*prev, f] if g.get("description")), None)
                        merged[k] = {"oneOf": [*prev, f], **({"description": desc} if desc else {})}
            return merged, set.intersection(*(sub[1] for sub in subs)), ".", chain
    props: dict = dict(v.get("properties") or {})
    req = set(v.get("required", []))
    entered = chain
    for m in v.get("allOf", []):
        if isinstance(m, dict) and ("$ref" in m or "properties" in m) and "if" not in m:
            sub = _record(m, defs, chain)
            if sub is not None and sub[2] == ".":
                props = {**sub[0], **props}
                req |= sub[1]
                entered = sub[3] if not v.get("properties") else entered   # a bare allOf of one definition is that definition
    if props:
        return props, req, ".", entered
    if v.get("type") == "array" and isinstance(v.get("items"), dict):
        sub = _record(v["items"], defs, chain)
        if sub is not None and sub[2] == ".":
            return sub[0], sub[1], "[].", sub[3]
    maps = [v["additionalProperties"]] if isinstance(v.get("additionalProperties"), dict) else []
    maps += [p for p in (v.get("patternProperties") or {}).values() if isinstance(p, dict)]
    for mv in maps:
        sub = _record(mv, defs, chain)
        if sub is not None and sub[2] == ".":
            return sub[0], sub[1], ".<key>.", sub[3]
    return None


UNIT_BRACKET = re.compile(r"\s*\[([^\[\]]+)\]\.?\s*$")


def _meaning(v: dict, defs: dict) -> tuple[str, str]:
    """The field's description (its own, else the one of the definition it names) and its unit: the bracket that ends the
    description (``... [t/h].``), the schemas' notation for the unit of a field."""
    desc = v.get("description")
    if not desc:
        d = _def_of(v, defs)
        desc = d.get("description") if d else None
    desc = re.sub(r"\s+", " ", (desc or "").strip())
    m = UNIT_BRACKET.search(desc)
    unit = ""
    if m:
        unit, desc = m.group(1).strip(), desc[:m.start()].rstrip()
        desc = desc if not desc or desc.endswith((".", ":", ")")) else desc + "."
    desc = desc.replace("verdict", "decision")   # the report's vocabulary; the field names stay verbatim
    return desc, unit


def schema_longtable(cid: str, version: str, schema_path: Path) -> None:
    """The appendix table of one contract: every field down to its leaves (through ``$ref``, ``$defs``, ``allOf``, ``items``
    and maps), with its type, range, requirement, unit and meaning as the schema states them."""
    s = _json(schema_path)
    defs = s.get("$defs", {})
    rows = []
    first: dict[str, str] = {}

    def field(path: str) -> str:
        """A dotted path in typewriter type that may break after a dot or an underscore (a long path fits its column)."""
        return r"\texttt{" + tex(path).replace(".", r".\allowbreak{}").replace(r"\_", r"\_\allowbreak{}") + "}"

    def walk(props: dict, prefix: str, required: set, chain: tuple[str, ...]) -> None:
        for k, v in props.items():
            if not isinstance(v, dict):
                continue
            name = prefix + k
            rng = _range_of(v, defs)
            desc, unit = _meaning(v, defs)
            sub = _record(v, defs, chain)
            # a definition's fields are listed once, under the first path that reaches it; a later path refers to it
            entered = sub[3][-1] if sub is not None and sub[3] != chain else None
            meaning = tex(desc) if desc else ""
            if entered in first:
                meaning = (meaning + " " if meaning else "") + "Its fields are those of " + field(first[entered]) + "."
            rows.append([field(name), tex(_type_of(v, defs)), breakable(tex(rng)) if rng else DASH,
                         "yes" if k in required else "no", tex(unit.replace("dimensionless", "--").replace("percentage points", "points")) if unit else DASH, meaning or DASH])
            if sub is not None and entered not in first:
                fields, req, sep, sub_chain = sub
                if entered is not None:
                    first[entered] = name
                walk(fields, name + sep, req, sub_chain)

    walk(s.get("properties", {}), "", set(s.get("required", [])), ())
    caption = (r"Fields of the " + tt_name(cid) + " contract, version $" + tex(version) + "$"
               + r", generated from its schema file " + tt_name(schema_path.name) + ": the dotted path of each field "
               r"down to its leaves (\texttt{[]} an element of a list, \texttt{<key>} any key of a map; a structure met "
               "again is listed once, where it first appears), its type, its range or allowed values as the schema states "
               "them, whether it is required at its level, its unit and its meaning.")
    head = r"Field & Type & Range or values & Req. & Unit & Meaning \\"
    lines = [r"\begingroup\scriptsize",
             r"\begin{longtable}{@{}L{0.20\textwidth} L{0.09\textwidth} L{0.16\textwidth} L{0.04\textwidth} "
             r"L{0.07\textwidth} L{0.30\textwidth}@{}}",
             r"\caption{" + caption + r"}\label{tab:schema-" + cid + r"}\\",
             r"\toprule", head, r"\midrule", r"\endfirsthead",
             r"\multicolumn{6}{@{}l}{\footnotesize Table~\thetable{} (continued)}\\", r"\toprule", head, r"\midrule",
             r"\endhead", r"\bottomrule", r"\endfoot"]
    # a schema field is quoted verbatim, so its key may be a word the checks refuse in prose: a field named verdict (the voice
    # check) and a key that is a method's ladder id (M1_residual, pred.M2: the internal-names check). The marker names it on
    # that line only, and only in the Field column: the Meaning column names every method by its name.
    def marker(r: list[str]) -> str:
        notes = [n for n, hit in (("voice-ok", "verdict" in r[0]), ("internal-name-ok", re.search(r"(?<![A-Za-z0-9])M\d", r[0])))
                 if hit]
        return (" % " + " ".join(notes) + ": schema field name") if notes else ""

    lines += [" & ".join(r) + r" \\" + marker(r) for r in rows]
    lines += [r"\end{longtable}", r"\endgroup"]
    write(f"schema-{cid}", schema_words(cid, "\n".join(lines)))


def schema_words(cid: str, text: str) -> str:
    """The appendix table in the report's words where a schema description does not use them: the schema of hp500-subspace
    names the setting-only line and the three methods by their ladder ids (the gate of ``check_internal_names``), and the schema
    of dem-history-match cites the study's coordination plan, which a reader cannot open. The schema files are not touched; their
    descriptions change at the next version of each contract."""
    if cid == "hp500-subspace":
        ladder_id = "B" + "-lin"
        text = text.replace("The setting-only line " + ladder_id, "The setting-only line")   # the schema names it twice
        text = text.replace(ladder_id + "'s predictions", "the predictions of the setting-only line")
        text = text.replace(ladder_id, "the setting-only line")
        order = "in the order " + ", ".join("A" + n for n in "534")   # the methods by their ladder ids
        text = text.replace(order + " and the exploratory stack", "in the order: the stiff-subspace engine, the multi-fidelity "
                            "engine, the nested stack, and the exploratory stack")
    text = re.sub(r" \([A-Z]{2}-\d{3}\)", "", text)   # a requirement id of the design document, which no reader of the report has
    if cid == "dem-history-match":
        text = text.replace(" (decision 2 of the coordination plan of the study)", "")
    return text


def schemas() -> None:
    for r in catalog_rows():
        path = ROOT / r["schema file"]
        if path.name.endswith(".schema.json"):
            schema_longtable(r["id"], r["version"], path)
    api = _json(ROOT / "docs" / "contracts" / "api.openapi.json")
    rows = []
    for p, ops in api["paths"].items():
        for verb, op in ops.items():
            summ = re.sub(r"\s+", " ", (op.get("summary") or op.get("description") or "").strip())
            if len(summ) > 120:
                summ = summ[:117].rsplit(" ", 1)[0] + " ..."
            rows.append([r"\texttt{" + tex(verb.upper() + " " + p) + "}", tex(", ".join(op.get("responses", {}).keys())),
                         tex(summ) if summ else DASH])
    version = next(r["version"] for r in catalog_rows() if r["id"] == "api")
    caption = (r"Routes of the \texttt{api} contract, version $" + tex(version) + r"$, generated from the OpenAPI document "
               r"\texttt{api.openapi.json}: each route with its method, the response codes it declares and its summary.")
    head = r"Route & Responses & Meaning \\"
    lines = [r"\begingroup\scriptsize",
             r"\begin{longtable}{@{}L{0.32\textwidth} L{0.12\textwidth} L{0.48\textwidth}@{}}",
             r"\caption{" + caption + r"}\label{tab:schema-api}\\", r"\toprule", head, r"\midrule", r"\endfirsthead",
             r"\multicolumn{3}{@{}l}{\footnotesize Table~\thetable{} (continued)}\\", r"\toprule", head, r"\midrule",
             r"\endhead", r"\bottomrule", r"\endfoot"]
    lines += [" & ".join(r) + r" \\" for r in rows]
    lines += [r"\end{longtable}", r"\endgroup"]
    write("schema-api", "\n".join(lines))


# ------------------------------------------------------------------------------------------------------------------------
# provenance
# ------------------------------------------------------------------------------------------------------------------------
HASHED = ["data/examples/hp500-surveys.csv", "data/examples/params.csv", "data/derived/hp500/backbone.json",
          "data/derived/hp500/loo.json", "data/derived/hp500/crusherbayes.json", "data/derived/hp500/comparison.json",
          "data/derived/model-metrics.json",
          "data/derived/models/surrogate.onnx", "data/derived/models/psd-ae.onnx", "data/derived/manifests/index.json",
          "data-pipeline/pipeline/model/crusher/labjaw.py", "docs/contracts/schemas/dem-run.schema.json",
          "data/derived/dem/jaw-lab.json"]


STUDY_COPY = "manuscripts/comminution-studio/data/crushdem-jaw-study.json"   # the copy of the package's study record, when it is there
FEED_STUDY_COPY = "manuscripts/comminution-studio/data/crushdem-jaw-study-feed.json"   # the copy of the study record of the feed (crushdem 0.8.0)


TABULATED_COPY = "manuscripts/comminution-studio/data/dem-jaw-lab-tabulated-contact.json"   # the document of the runs with the contact the paper tabulates


VALIDATION_COPY = "manuscripts/comminution-studio/data/crushdem-jaw-validation.json"   # a copy of the package's validation record of its laboratory jaw case


def numbers_dem_validation() -> None:
    """The macros of the runs of the package's validation record of its laboratory jaw case (the coarse feed, the contact the
    paper tabulates, the replacement without the two rules), read from the archived copy of that record
    (``data/crushdem-jaw-validation.json``): how many runs it holds and how each ended, and what the run that stalled still
    held: ``\\demVal<Name>``. The text says where the feed bridged with and without the two rules, so the counts are not typed."""
    d = _json(ROOT / VALIDATION_COPY)
    finals = {name: r["attempts"][r["final_attempt"]] for name, r in d["runs"].items()}
    by = {s: sorted(n for n, a in finals.items() if a["status"] == s) for s in {a["status"] for a in finals.values()}}
    if set(by) != {"complete", "overlap_error", "stalled"} or len(by["stalled"]) != 1 or len(by["complete"]) != 1:
        raise SystemExit(f"{VALIDATION_COPY}: the text names one complete run, one stalled run and the rest with the overlap error; the record has {by}")
    done, stalled = d["runs"][by["complete"][0]], finals[by["stalled"][0]]
    if len(done["attempts"]) != 2 or done["frequency_hz"] != 6.0:
        raise SystemExit(f"{VALIDATION_COPY}: the text says the complete run is the 6 Hz one, at its relaxed limit")
    flow = stalled["flow"]
    if stalled["n_unbroken_held"] != flow["n_hold"]:
        raise SystemExit(f"{VALIDATION_COPY}: the text says every sphere the stalled run held is unbroken")
    mac = [f"\\newcommand{{\\demValRuns}}{{{len(finals)}}}", f"\\newcommand{{\\demValOverlapError}}{{{len(by['overlap_error'])}}}",
           f"\\newcommand{{\\demValStalledHeld}}{{{flow['n_hold']}}}", f"\\newcommand{{\\demValStalledFed}}{{{flow['n_in']}}}",
           f"\\newcommand{{\\demValStalledHeldKg}}{{{flow['hold_up_kg']:.2f}}}",
           f"\\newcommand{{\\demValStalledHeldMeanKg}}{{{flow['hold_up_kg'] / flow['n_hold']:.2f}}}",
           f"\\newcommand{{\\demValStalledFedMeanKg}}{{{flow['mass_in_kg'] / flow['n_in']:.2f}}}",
           f"\\newcommand{{\\demValStalledStrokes}}{{{stalled['strokes']}}}",
           f"\\newcommand{{\\demValStalledUnbroken}}{{{stalled['n_unbroken_held']}}}",
           f"\\newcommand{{\\demValStalledLargestMm}}{{{stalled['held_largest_mm']:.0f}}}",
           f"\\newcommand{{\\demValPackageVersion}}{{{d['crushdem_version']}}}"]
    write("numbers-dem-validation", "\n".join(mac))


def hashes() -> None:
    rows, lines = [], []
    for rel in [*HASHED, *([STUDY_COPY] if (ROOT / STUDY_COPY).is_file() else []), *([FEED_STUDY_COPY] if (ROOT / FEED_STUDY_COPY).is_file() else []),
                TABULATED_COPY, VALIDATION_COPY]:
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        lines.append(f"{h}  {rel}")
        rows.append([r"\texttt{" + tex(rel) + "}", r"\texttt{" + h[:16] + r"\ldots}"])
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    write("tab-hashes", tabular("@{}l l@{}", ["Artifact", "SHA-256 (first 16 hex digits)"], rows))


def parity_numbers() -> None:
    """The size of the shared engine reference and the largest relative difference of the Python engine against it,
    recomputed with the comparison of ``tests/test_crusher_engine.py`` (needs pytest importable, as in the pipeline venv)."""
    sys.path.insert(0, str(ROOT / "tests"))
    import test_crusher_engine as t  # noqa: E402

    ref = _json(ROOT / "tests" / "fixtures" / "engine-reference.json")
    worst = 0.0
    for p in ref["points"]:
        got = t.python_point(p, ref["scaler"])
        worst = max(worst, t._worst_rel({"result": p["result"], "features": p["features"]}, got))
    mant, exp = f"{worst:.1e}".split("e")
    # the setting-only line in closed form: leverages h_ii of the survey settings and the leave-one-out residuals e_i / (1 - h_ii)
    import numpy as np

    with (ROOT / "data" / "examples" / "hp500-surveys.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    s = np.array([float(r["css_mm"]) for r in rows])
    lev = 1.0 / s.size + (s - s.mean()) ** 2 / np.sum((s - s.mean()) ** 2)
    A = np.column_stack([np.ones(s.size), s])
    out = {}
    for key, col in (("P", "power_kw"), ("Q", "feed_tph")):
        y = np.array([float(r[col]) for r in rows])
        coef = np.linalg.lstsq(A, y, rcond=None)[0]
        e = y - A @ coef
        out[key] = (100 * np.mean(np.abs(e / y)), 100 * np.mean(np.abs(e / (1 - lev) / y)))
    write("numbers", "\n".join([
        f"\\newcommand{{\\nrefpoints}}{{{len(ref['points'])}}}",
        f"\\newcommand{{\\refworst}}{{{mant}\\times10^{{{int(exp)}}}}}",
        f"\\newcommand{{\\levmin}}{{{lev.min():.3f}}}",
        f"\\newcommand{{\\levmax}}{{{lev.max():.3f}}}",
        f"\\newcommand{{\\lineinP}}{{{out['P'][0]:.2f}}}",
        f"\\newcommand{{\\linelooP}}{{{out['P'][1]:.2f}}}",
        f"\\newcommand{{\\lineinQ}}{{{out['Q'][0]:.2f}}}",
        f"\\newcommand{{\\linelooQ}}{{{out['Q'][1]:.2f}}}",
    ]))



# ---------------------------------------------------------------------------------------------------------------------
# the laboratory jaw: the capacity model of Sastri (1994), the discrete element case and the measurements it is held to
# ---------------------------------------------------------------------------------------------------------------------
def _literal_assignments(path: Path, names: set[str]) -> dict:
    """The literal values assigned to ``names`` at module level of a Python file, read without importing it (so the printed
    Table 2 of Sastri 1994 stays in ONE place, tests/test_labjaw.py, and the report reads it from there)."""
    import ast

    out: dict = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in names:
                out[target.id] = ast.literal_eval(node.value)
            elif isinstance(target, ast.Tuple) and all(isinstance(e, ast.Name) for e in target.elts):
                keys = [e.id for e in target.elts]
                if names.issuperset(keys):
                    out.update(dict(zip(keys, ast.literal_eval(node.value))))
    missing = names - out.keys()
    if missing:
        raise KeyError(f"{path.name} no longer assigns {sorted(missing)} as literals")
    return out


def tab_sastri_table2() -> None:
    """The nine rows of Table 2 of Sastri (1994) (Hersam's laboratory jaw), recomputed by the product's laboratory-jaw module
    against the printed column, and the numbers of the laboratory jaw of Barrios et al. that the text quotes."""
    from pipeline.model.crusher import labjaw as lj

    held = _literal_assignments(ROOT / "tests" / "test_labjaw.py",
                                {"TABLE_2", "HERSAM_W_M", "HERSAM_D_M", "HERSAM_N_RPM", "HERSAM_S_M"})
    rows, rels, worst, worst_row = [], [], 0.0, 0
    for i, (t_m, t_over_g, fav_over_g, k1_printed, printed, density) in enumerate(held["TABLE_2"], 1):
        gape = t_m / t_over_g
        vh = lj.volumetric_capacity_m3_h(held["HERSAM_N_RPM"], held["HERSAM_W_M"], held["HERSAM_S_M"], t_m, gape, held["HERSAM_D_M"])
        k1 = lj.feed_factor(fav_over_g * gape, gape)
        got = vh * k1 * 1.0 * density
        rel = 100.0 * (got - printed) / printed
        rels.append(rel)
        if abs(rel) > abs(worst):
            worst, worst_row = rel, i
        rows.append([str(i), num(1e3 * t_m, 2), num(t_over_g, 4), num(fav_over_g, 3), num(k1_printed, 3), num(k1, 3),
                     num(density, 2), num(printed, 3), num(got, 3), num(rel, 2)])
    head = ["Row", "$T$ (mm)", "$T/G$", r"$\bar F/G$", r"$k_{\mathrm F}$ printed", r"$k_{\mathrm F}$ computed",
            r"$\rho_s$ (t/m$^3$)", r"$Q_{\mathrm S}$ printed (t/h)", r"$Q_{\mathrm S}$ computed (t/h)", "Difference (\\%)"]
    write("tab-sastri-table2", tabular("@{}r r r r r r r r r r@{}", head, rows))
    jaw = lj.OTSUKA_BARRIOS_2020
    g, s_m, t_m = jaw.gape_mm / 1e3, 7.5e-3, jaw.throw_mm / 1e3
    depth = lj.depth_between_jaws_m(g)
    nc = lj.critical_speed_rpm(g, s_m, t_m, depth)
    n_rows = len(held["TABLE_2"])
    within = sum(1 for r in rels if abs(r) <= 0.2)
    write("numbers-labjaw", "\n".join([
        f"\\newcommand{{\\labjawDepth}}{{{depth:.4f}}}",
        f"\\newcommand{{\\labjawCrit}}{{{nc:.0f}}}",
        f"\\newcommand{{\\labjawKT}}{{{lj.throw_factor(t_m, g):.3f}}}",
        f"\\newcommand{{\\sastriRows}}{{{n_rows}}}",
        f"\\newcommand{{\\sastriWithin}}{{{within}}}",
        f"\\newcommand{{\\sastriWorstRow}}{{{worst_row}}}",
        f"\\newcommand{{\\sastriWorstPct}}{{{abs(worst):.1f}}}",
        f"\\newcommand{{\\sastriHersamN}}{{{held['HERSAM_N_RPM']:.0f}}}",
        f"\\newcommand{{\\sastriMatch}}{{{100 * (lj.CRITICAL_SPEED_COEF ** 2 / (lj.HIGH_SPEED_COEF * lj.G_M_S2) - 1):.2f}}}",
    ]))


def _crushdem():
    try:
        import crushdem  # noqa: F401
        from crushdem.cases import barrios2020 as case
        from crushdem.machines import barrios_contact_table, jaw_barrios2020
    except ImportError as exc:  # the committed fragments stay as they are
        print(f"crushdem is not importable ({exc}): tab-dem-parameters and tab-lab-measured are not regenerated")
        return None
    return case, barrios_contact_table, jaw_barrios2020


def _sci_math(x: float, digits: int = 3) -> str:
    """A number as a mantissa times a power of ten, for math mode (no dollar signs): 1.58\times10^{9}."""
    mant, _, exp = f"{x:.{digits - 1}e}".partition("e")
    return f"{float(mant):g}\\times10^{{{int(exp)}}}"


def _sci_math_up(x: float, digits: int = 2) -> str:
    """An upper bound in the form of ``_sci_math``: the mantissa rounded up, so the printed value is never below ``x``."""
    exp = math.floor(math.log10(x))
    scale = 10.0 ** (digits - 1)
    mant = math.ceil(round(x / 10.0 ** exp * scale, 9)) / scale
    if mant >= 10.0:
        mant, exp = mant / 10.0, exp + 1
    return f"{mant:g}\\times10^{{{exp}}}"


def _replay_range_macros(pts: list[dict]) -> list[str]:
    """The quantisation ranges of the replay files (the same for every point, from the chamber's geometry): x, y and z in mm."""
    encs = [p["simulation"]["replay"]["encoding"] for p in pts if p["simulation"].get("replay")]
    if not encs:
        return []
    keys = ("x_range_mm", "y_range_mm", "z_range_mm")
    assert all(e[k] == encs[0][k] for e in encs for k in keys), "the replay ranges differ between points"
    out = []
    for k, w in zip(keys, ("X", "Y", "Z")):
        lo, hi = encs[0][k]
        out += [f"\\newcommand{{\\demReplay{w}Lo}}{{{lo:g}}}", f"\\newcommand{{\\demReplay{w}Hi}}{{{hi:g}}}"]
    return out


def _median_overlap(e50: float, rho: float, e_star: float, share: float, pair: bool = False) -> float:
    """The overlap over the radius at which a sphere held by two contacts holds, as its share of their Hertz energy, the
    specific energy e50 [J/kg]: between two plates (R* = R) or between two equal spheres (R* = R / 2)."""
    geometry = math.sqrt(2.0) if pair else 1.0
    return (e50 * 5.0 * math.pi * rho * geometry / (4.0 * share * e_star)) ** 0.4


def tab_dem_parameters() -> None:
    """Every parameter of the discrete element model of the laboratory jaw with its value as the installed package holds it for
    the settings of the product's case, its unit and where it comes from: the paper's tables and figures, the package's
    derivation of the contact and of the ore from the paper's single-particle tests, an assumption, or a package default. Also
    the numbers the method text states (the overlaps at which a sphere breaks with each contact, the failure overlap of the
    tests, the two mappings of the ore), computed here from the package and never typed."""
    got = _crushdem()
    if got is None:
        return
    case, _, jaw = got
    import crushdem
    from crushdem.breakage import median_fracture_energy
    from crushdem.breakage import replacement as rep
    from crushdem.core.materials import effective_modulus

    first, second = case.SETTINGS["single_particle"], case.SETTINGS["open_side_from_product"]
    dig = case.load_digitised()
    m = jaw()
    prov = {n: v for n, v, _ in m.provenance}
    ore, der = case.paper_ore("A", seed=1, route=first.contact)
    ore_tab, _ = case.paper_ore("A", seed=1, route="table3")
    ct, ct_tab = case.contact_table(first.contact, dig), case.contact_table("table3", dig)
    ore_m, steel_m = ct.materials
    ore_m_tab = ct_tab.materials[0]
    bounds = case.bounds_for(first, dig)
    fo, fo_tab = case.tests_failure_overlap(first.contact, dig), case.tests_failure_overlap("table3", dig)
    shear = lambda mat: mat.youngs_modulus / (2.0 * (1.0 + mat.poisson))  # noqa: E731
    paper, derived, assumed, default = "paper", "derived from the paper", "assumption", "package default"

    def g(x: float) -> str:
        return "$" + _sci_math(x, 4) + "$"

    y_star, y_pair = effective_modulus(ore_m, steel_m), effective_modulus(ore_m, ore_m)
    y_star_tab, y_pair_tab = effective_modulus(ore_m_tab, steel_m), effective_modulus(ore_m_tab, ore_m_tab)
    rows = [
        ["Machine", "", "", "", ""],
        ["Feed opening, width and gap", r"$w$, $G$", f"{1e3 * prov['width_m']:g} and {1e3 * prov['top_gap_m']:g}", "mm", paper + ", Table 2"],
        ["Closed-side setting", r"$S$", f"{1e3 * prov['closed_side_setting_m']:g}", "mm", paper + ", Table 2"],
        ["Swing jaw throw (read as the opening of the bottom edge)", r"$T$", f"{1e3 * first.throw_m:g}", "mm", paper + ", Table 2 (reading: " + assumed + ")"],
        ["Throw of the second case (an open side of " + f"{1e3 * (prov['closed_side_setting_m'] + second.throw_m):g}" + "~mm)", r"$T$", f"{1e3 * second.throw_m:g}", "mm",
         "calibration: the largest sieve of the measured product that holds any, paper, Fig.~7a"],
        ["Stroke frequency", r"$f$", f"{prov['frequency_hz']:g}", "Hz", paper + ", Table 2"],
        ["Nip angle between the plates", r"$\psi_{\mathrm n}$", f"{first.nip_angle_deg:g}", "deg", assumed],
        ["Plate height and length", r"$H_{\mathrm p}$, $L_{\mathrm p}$", f"{1e3 * prov['plate_height_m']:.1f} and {1e3 * prov['plate_length_m']:.1f}", "mm", "derived from the gaps and the nip angle"],
        ["Peak swing angle", r"$\theta_{\max}$", f"{prov['swing_angle_max_rad']:.5f}", "rad", "derived: the bottom edge opens by the throw"],
        ["Swing law", "", "harmonic rocking about the top pivot", "", assumed],
        ["Contacts", "", "", "", ""],
        ["Ore density and Poisson ratio", r"$\rho$, $\nu_{\mathrm P}$", f"{ore_m.density:g}, {ore_m.poisson:g}", "kg/m$^3$, --", paper + ", Table 3"],
        ["Ore shear modulus of the contact", r"$G_{\mathrm{sh}}$", g(shear(ore_m)), "Pa", derived + ": Hertz fit of the calibrated sphere of Fig.~6a"],
        ["Ore shear modulus as tabulated (not used by the case)", r"$G_{\mathrm{sh}}$", g(shear(ore_m_tab)), "Pa", paper + ", Table 3"],
        ["Steel density, shear modulus, Poisson ratio", r"$\rho$, $G_{\mathrm{sh}}$, $\nu_{\mathrm P}$", f"{steel_m.density:g}, {g(shear(steel_m))}, {steel_m.poisson:g}", "kg/m$^3$, Pa, --", paper + ", Table 3"],
        ["Effective modulus, ore on steel and ore on ore", r"$Y^{\ast}$", f"{g(y_star)} and {g(y_pair)}", "Pa", "derived from the moduli above"],
        ["Restitution, friction, rolling friction of ore on ore", r"$e_{\mathrm r}$, $\mu_{\mathrm c}$, $\mu_{\mathrm r}$", f"{ct.restitution[0][0]:g}, {ct.mu[0][0]:g}, {ct.mu_r[0][0]:g}", "--", paper + ", Table 4"],
        ["Restitution, friction, rolling friction of steel on ore", r"$e_{\mathrm r}$, $\mu_{\mathrm c}$, $\mu_{\mathrm r}$", f"{ct.restitution[0][1]:g}, {ct.mu[0][1]:g}, {ct.mu_r[0][1]:g}", "--", paper + ", Table 4"],
        ["Tangential damping ratio", r"$x_{\gamma,t}$", f"{ct.xt[0][0]:g}", "--", default],
        ["Ore (breakage), derived in the package from the single-particle tests of Fig.~6b", "", "", "", ""],
        ["Fracture energy at large size", r"$E_\infty$", f"{ore.e_inf:.2f}", "J/kg", derived + ", fit to the two coarse classes, mapped with the contact above"],
        ["Size scale of the size effect", r"$d_0$", f"{1e3 * ore.d0:.1f}", "mm", derived + ", same fit"],
        ["Size exponent", r"$\phi_E$", f"{ore.phi:g}", "--", assumed + ": the gneiss value of Tavares (2022), fixed"],
        ["Variance of the logarithm of the fracture energy", r"$\sigma_E^2$", f"{ore.variance:g}", "--",
         f"{derived}: the data give {der['variance_from_data']:.2f}, limited to the upper end of the range of Tavares (2022)"],
        ["Damage coefficient", r"$\gamma_D$", f"{ore.gamma:g}", "--", assumed + ": Tavares (2022), mean of 3 to 4"],
        ["Maximum $t_{10}$ of one event and exponent", r"$A$, $b'$", f"{ore.a_max:g}, {ore.b_prime:g}", "\\%, --", assumed + ": the gneiss row of Tavares (2022), Table 4"],
        ["Upper truncation of the fracture energy", r"$E_{\max}/E_{50}$", r"$\infty$", "--", assumed + ": the plain lognormal (no value is published)"],
        ["Smallest sphere kept", r"$d_{\min}$", f"{1e3 * ore.min_diameter:g}", "mm", assumed],
        ["The replacement and its bounds", "", "", "", ""],
        ["Largest injected energy over the absorbed energy", r"$f_{\mathrm{inj}}$", f"{bounds.max_injection_fraction:g}", "--", default],
        ["Fraction of the parent's load the pieces may keep", r"$r_{\mathrm{ld}}$", f"{bounds.retained_load_fraction:g}", "--", "the settings of the case: the pieces keep what the parent held"],
        ["Failure overlap", r"$\varepsilon_{\mathrm{fail}}$", f"{bounds.failure_overlap:.4f}", "of the radius",
         f"{derived}: the largest overlap of the {fo['n_tests']} single-particle tests of Fig.~6b with the contact above"],
        ["Start regions of a placement", "", ", ".join(f"{x:g}" for x in rep.START_SCALES), "parent radii", default],
        ["Tolerance on an overlap and sweeps of the relaxation", "", f"{g(bounds.max_relax_overlap)} and {bounds.max_relax_iterations}", "of the smaller radius, --", default],
        ["Event energy below which no damage is taken", "", g(bounds.min_damage_energy_fraction), "of the energy the sphere can sustain", default],
        ["Run control", "", "", "", ""],
        ["Time step as a fraction of the Rayleigh time of the smallest sphere", "", "0.1", "--", "package default of the case"],
        ["Steps between services of the feed, the discharge and the breakage", "", "the time of 50 steps of the tabulated contact", "", "package: the service keeps its interval in time"],
        ["Overlap limits tried in turn", "", " and ".join(f"{x:g}" for x in first.overlap_ladder), "of the smaller radius", "the settings of the case"],
        ["Strokes without progress that stop a run as stalled", "", "40", "strokes", "package default of the case command"],
        ["Largest number of strokes", "", "400", "strokes", "package default of the case command"],
    ]
    caption = (r"Parameters of the discrete element model of the laboratory jaw as the installed package \texttt{crushdem} holds them for the "
               r"settings of the product's case (\texttt{" + tex(first.name) + r"}): the machine from the paper's Table 2, the contact from its "
               "single-particle curve, the ore and the failure overlap derived in the package from its single-particle tests (pass A of the two "
               "digitisation passes), the bounds of the replacement and the run control, each with its unit and its origin: the paper, a "
               "derivation from the paper, an assumption, a calibration (the throw of the second case alone) or a package default. Generated "
               "from the installed package.")
    head = r"Parameter & Symbol & Value & Unit & Origin \\"
    lines = [r"\begingroup\scriptsize",
             r"\begin{longtable}{@{}L{0.28\textwidth} L{0.09\textwidth} L{0.13\textwidth} L{0.10\textwidth} L{0.26\textwidth}@{}}",
             r"\caption{" + caption + r"}\label{tab:dem-params}\\", r"\toprule", head, r"\midrule", r"\endfirsthead",
             r"\multicolumn{5}{@{}l}{\footnotesize Table~\thetable{} (continued)}\\", r"\toprule", head, r"\midrule", r"\endhead",
             r"\bottomrule", r"\endfoot"]
    for r in rows:
        if not r[1] and not r[2] and not r[3]:
            lines.append(r"\multicolumn{5}{@{}l}{\emph{" + r[0] + r"}} \\")
        else:
            lines.append(" & ".join(r) + r" \\")
    lines += [r"\end{longtable}", r"\endgroup"]
    write("tab-dem-parameters", "\n".join(lines))

    # --- the numbers of the method text: computed from the package, never typed ----------------------------------------
    chk = case.contact_check_fig6a(dig)
    at = chk["at_8500_n"]
    rho = ore_m.density
    share, share_tab = float(ct.energy_share[0][1]), float(ct_tab.energy_share[0][1])
    pair_share, pair_share_tab = float(ct.energy_share[0][0]), float(ct_tab.energy_share[0][0])

    def eps(d_mm: float, o, e_star: float, sh: float, pair: bool = False) -> float:
        return _median_overlap(float(median_fracture_energy(d_mm / 1000.0, o)), rho, e_star, sh, pair)

    coarse_mm = 1e3 * case.SIZE_CLASS_MEAN_M["63/53"]
    per = fo["per_class"]
    # the largest piece of a sphere broken at its median fracture energy, as the package draws the progeny (2000 parents of the
    # coarsest class, a fixed seed): its diameter over the parent's, and the t10 of that event
    import numpy as np
    from crushdem.breakage.progeny import draw_progeny
    from crushdem.breakage.tavares import t10_of_energy
    d_par = case.SIZE_CLASS_MEAN_M["63/53"]
    t10_frac = float(t10_of_energy(float(median_fracture_energy(d_par, ore)), d_par, ore))
    rng = np.random.default_rng(1)
    mass_par = rho * math.pi / 6.0 * d_par**3
    piece = np.quantile([draw_progeny(mass_par, d_par, rho, t10_frac, ore.min_diameter, rng).diameters[0] / d_par for _ in range(2000)],
                        [0.05, 0.5, 0.95])
    mac = [
        f"\\newcommand{{\\demLargestPieceLo}}{{{piece[0]:.2f}}}",
        f"\\newcommand{{\\demLargestPieceMedian}}{{{piece[1]:.2f}}}",
        f"\\newcommand{{\\demLargestPieceHi}}{{{piece[2]:.2f}}}",
        f"\\newcommand{{\\demTtenAtFracture}}{{{t10_frac:.1f}}}",
        f"\\newcommand{{\\demPackageVersion}}{{{'.'.join(str(int(x)) for x in crushdem.__version__.split('.'))}}}",
        f"\\newcommand{{\\demStiffRatio}}{{{chk['stiffness_ratio']:.1f}}}",
        f"\\newcommand{{\\demSigmaData}}{{{der['variance_from_data']:.2f}}}",
        f"\\newcommand{{\\demPhiFree}}{{{der['free_three_class_fit']['phi']:.2f}}}",
        f"\\newcommand{{\\demYstarTable}}{{{_sci_math(y_star_tab)}}}",
        f"\\newcommand{{\\demYstarFig}}{{{_sci_math(y_star)}}}",
        f"\\newcommand{{\\demYstarPairFig}}{{{_sci_math(y_pair)}}}",
        f"\\newcommand{{\\demYoungFig}}{{{_sci_math(ore_m.youngs_modulus)}}}",
        f"\\newcommand{{\\demYoungTable}}{{{_sci_math(ore_m_tab.youngs_modulus)}}}",
        f"\\newcommand{{\\demShareWallFig}}{{{share:.2f}}}",
        f"\\newcommand{{\\demShareWallTable}}{{{share_tab:.2f}}}",
        f"\\newcommand{{\\demCoarseMeanMm}}{{{coarse_mm:g}}}",
        f"\\newcommand{{\\demEpsTableCoarse}}{{{eps(coarse_mm, ore_tab, y_star_tab, share_tab):.3f}}}",
        f"\\newcommand{{\\demEpsTableTen}}{{{eps(10.0, ore_tab, y_star_tab, share_tab):.2f}}}",
        f"\\newcommand{{\\demEpsTableFine}}{{{eps(5.6, ore_tab, y_star_tab, share_tab):.2f}}}",
        f"\\newcommand{{\\demEpsTableTenPair}}{{{eps(10.0, ore_tab, y_pair_tab, pair_share_tab, True):.2f}}}",
        f"\\newcommand{{\\demEpsFigCoarse}}{{{eps(coarse_mm, ore, y_star, share):.3f}}}",
        f"\\newcommand{{\\demEpsFigTen}}{{{eps(10.0, ore, y_star, share):.3f}}}",
        f"\\newcommand{{\\demEpsFigFine}}{{{eps(5.6, ore, y_star, share):.3f}}}",
        f"\\newcommand{{\\demEpsFigTenPair}}{{{eps(10.0, ore, y_pair, pair_share, True):.2f}}}",
        f"\\newcommand{{\\demFailureOverlap}}{{{fo['value']:.3f}}}",
        f"\\newcommand{{\\demFailureOverlapPassB}}{{{fo['pass_B']:.3f}}}",
        f"\\newcommand{{\\demFailureTests}}{{{fo['n_tests']}}}",
        f"\\newcommand{{\\demFailureCoarse}}{{{per['63/53']['max']:.3f}}}",
        f"\\newcommand{{\\demFailureMid}}{{{per['31.5/26.5']['max']:.3f}}}",
        f"\\newcommand{{\\demFailureFine}}{{{per['16.0/13.2']['max']:.3f}}}",
        f"\\newcommand{{\\demFailureFineMedian}}{{{per['16.0/13.2']['median']:.3f}}}",
        f"\\newcommand{{\\demFailureTable}}{{{fo_tab['value']:.2f}}}",
        f"\\newcommand{{\\demFailureTableMedian}}{{{fo_tab['per_class']['16.0/13.2']['median']:.2f}}}",
        f"\\newcommand{{\\demEinfTable}}{{{ore_tab.e_inf:.2f}}}",
        f"\\newcommand{{\\demEinfFig}}{{{ore.e_inf:.2f}}}",
        f"\\newcommand{{\\demOreRatio}}{{{ore.e_inf / ore_tab.e_inf:.2f}}}",
        f"\\newcommand{{\\demFigSixaExperimentJ}}{{{at['experiment_energy_to_peak_j']:.1f}}}",
        f"\\newcommand{{\\demFigSixaSphereJ}}{{{at['fig6a_dem_total_work_j']:.1f}}}",
        f"\\newcommand{{\\demFigSixaTableJ}}{{{at['table3_total_work_j']:.1f}}}",
        f"\\newcommand{{\\demThrowSecond}}{{{1e3 * second.throw_m:g}}}",
        f"\\newcommand{{\\demOpenSideSecond}}{{{1e3 * (prov['closed_side_setting_m'] + second.throw_m):g}}}",
        f"\\newcommand{{\\demOpenSideFirst}}{{{1e3 * (prov['closed_side_setting_m'] + first.throw_m):g}}}",
    ]
    write("numbers-dem", "\n".join(mac))


def tab_lab_measured() -> None:
    """What the laboratory tests measured at the three feed classes, as the package digitised it from the figures of the paper
    (two passes: the mean is the value, their difference the digitisation noise)."""
    got = _crushdem()
    if got is None:
        return
    case = got[0]
    rows = []
    for fc in ("63/52", "31.5/26.5", "16/13.2"):
        m = case.measured(fc)
        rows.append([tex(fc), f"{num(m.throughput_kg_h, 1)} $\\pm$ {num(m.throughput_noise_kg_h, 1)}",
                     num(m.net_power_kw, 4) if fc == "63/52" else f"{num(m.net_power_kw, 4)} $\\pm$ {num(m.net_power_noise_kw, 4)}",
                     f"{num(m.product['noise_pct_max'], 2)} and {num(m.product['noise_pct_rms'], 2)}"])
    write("tab-lab-measured", tabular("@{}l r r r@{}", ["Feed class (mm)", "Throughput (kg/h)", "Net power (kW)",
                                                        "Product, largest and rms pass difference (points)"], rows))
    dig = case.load_digitised()
    noise = dig["fig6b_noise"]
    fit = case.contact_check_fig6a(dig)                                   # the Hertz fit of the single-particle curve of Fig. 6a, both passes
    pa, pb = fit["passes"]["A"], fit["passes"]["B"]
    write("numbers-lab", "\n".join([
        f"\\newcommand{{\\labFsixNoiseMax}}{{{100 * max(v['max_abs_ln_force'] for v in noise.values()):.1f}}}",
        f"\\newcommand{{\\labFsixN}}{{{noise['63/53']['n_pairs']}}}",
        "\\newcommand{\\labQcross}{%.0f}" % (0.5 * sum(dig["throughput_kg_h"]["cross_check_fig13a_time_mean_1_to_24_5_s"][k] for k in ("A", "B"))),
        f"\\newcommand{{\\labFigSixaEstarA}}{{{_sci_math(pa['dem_e_star_pa'])}}}",
        f"\\newcommand{{\\labFigSixaEstarB}}{{{_sci_math(pb['dem_e_star_pa'])}}}",
        f"\\newcommand{{\\labFigSixaEstarNoisePct}}{{{100 * fit['fig6a_dem_e_star_pa']['noise'] / fit['fig6a_dem_e_star_pa']['mean']:.0f}}}",
        f"\\newcommand{{\\labFigSixaPointsA}}{{{pa['dem_fit_points']}}}",
        f"\\newcommand{{\\labFigSixaPointsB}}{{{pb['dem_fit_points']}}}",
        f"\\newcommand{{\\labFigSixaRmsA}}{{{pa['dem_fit_rms_ln']:.2f}}}",
        f"\\newcommand{{\\labFigSixaRmsB}}{{{pb['dem_fit_rms_ln']:.2f}}}",
        f"\\newcommand{{\\labFigSixaSphereMm}}{{{1e3 * fit['sphere_diameter_m']:g}}}",
        f"\\newcommand{{\\labFigSixaPeakKn}}{{{0.5e-3 * (pa['experiment_peak_force_n'] + pb['experiment_peak_force_n']):.2f}}}",
        f"\\newcommand{{\\labFigSixaPeakMm}}{{{0.5e3 * (pa['experiment_peak_displacement_m'] + pb['experiment_peak_displacement_m']):.2f}}}",
        f"\\newcommand{{\\labFigSixaTableTravelMm}}{{{1e3 * fit['at_8500_n']['table3_platen_travel_m']:.2f}}}",
        f"\\newcommand{{\\labFigSixaSphereTravelMm}}{{{1e3 * fit['at_8500_n']['fig6a_dem_platen_travel_m']:.2f}}}",
    ]))



# ---------------------------------------------------------------------------------------------------------------------
# the committed document of the laboratory jaw (contract dem-run): data/derived/dem/jaw-lab.json
# ---------------------------------------------------------------------------------------------------------------------
DEM_DOC = DER / "dem" / "jaw-lab.json"
POINT_WORD = {"63-52": "Coarse", "31.5-26.5": "Mid", "16-13.2": "Fine"}
PAIR_NAME = {"simulation_vs_measured": "particle simulation against measurement",
             "population_balance_vs_measured": "population balance against measurement",
             "population_balance_vs_simulation": "population balance against particle simulation",
             "second_case_vs_measured": "second case against measurement", "third_case_vs_measured": "third case against measurement"}
SIDE_SHORT = {"simulation_vs_measured": "sim/meas", "population_balance_vs_measured": "pb/meas", "population_balance_vs_simulation": "pb/sim",
              "second_case_vs_measured": "cal/meas", "third_case_vs_measured": "fed/meas"}
PAIR_WORD = {"simulation_vs_measured": "SimMeas", "population_balance_vs_measured": "PbMeas", "population_balance_vs_simulation": "PbSim",
             "second_case_vs_measured": "CalMeas", "third_case_vs_measured": "FedMeas"}
FIRST_PAIRS = ("simulation_vs_measured", "population_balance_vs_measured", "population_balance_vs_simulation")   # the product's case
SECOND_PAIR = "second_case_vs_measured"                                                                           # the calibration
THIRD_PAIR = "third_case_vs_measured"              # the calibration fed at the measured throughput (its throughput is imposed)
CASE_BLOCKS = ("simulation", "second_case", "third_case")                                                        # the three runs of a point
QUANTITY_NAME = {"throughput": ("throughput", "kg/h", 1), "net_power": ("net power", "kW", 3), "reduction_ratio": ("reduction ratio", "--", 2)}
STATUS_WORD = {"complete": "complete", "overlap_error": "overlap error", "stalled": "stalled", "max_strokes": "stroke limit", "max_wall": "wall-time limit"}


def _dem() -> dict:
    """The committed document with each measured value that carries its source reduced to the value (its digitisation noise kept
    beside it as ``<name>_noise``)."""
    d = _json(DEM_DOC)
    for p in d["points"]:
        m = p["measured"]
        for k in list(m):
            if isinstance(m[k], dict) and "digitisation_noise" in m[k]:
                m[k + "_noise"] = m[k]["digitisation_noise"]
                m[k] = m[k]["value"]
    return d


def _v(x: object, nd: int = 2) -> str:
    """A value to nd decimals in math mode, or the dash for an absent one (never a made-up number)."""
    return DASH if x is None else num(x, nd)


def _limit_text(a: dict) -> str:
    return f"{a['max_overlap_fraction']:g}: " + STATUS_WORD.get(a["status"], a["status"].replace("_", " ")) + f" ({a['strokes']})"


def _last_discharge(ser: dict, batch_kg: float) -> int:
    """The last stroke of a run that counted as progress, 0 when none did, from the per-stroke series of the document: the rule of
    the package's own stall count (a stroke at which the mass passed exceeds the mass passed at the last such stroke by more than
    a thousandth of the batch). A run that stalls strokes on after it with nothing passing."""
    last_passed, last = 0.0, 0
    for k, passed in zip(ser["stroke"], ser["passed_kg"]):
        if passed > last_passed + 1e-3 * batch_kg:
            last_passed, last = passed, int(k)
    return last


def _kg_per_stroke(s: dict, batch_kg: float) -> float | None:
    """The mass passed at the run's last discharge over the strokes up to it [kg per stroke]; None when nothing passed."""
    last = _last_discharge(s["series"], batch_kg)
    return s["series"]["passed_kg"][list(s["series"]["stroke"]).index(last)] / last if last else None


def _feed_text(s: dict) -> str:
    """How a run was fed, from its block: the level's height and the services that waited for it, or that the batch was offered at once."""
    h = s["feed"]["level_height_mm"]
    return "offered at once" if h is None else f"{num(h, 1)}; {s['level_waits']}"


def _runs_rows(pts: list[dict], key: str, batch_kg: float) -> list[list[str]]:
    """The rows of the table of the three runs of one case (``key`` is the point's block: simulation or second_case)."""
    rows = []

    def row(label, fn):
        rows.append([label] + [fn(p[key]) for p in pts])

    row("State of the run", lambda s: tex(STATUS_WORD.get(s["status"], s["status"].replace("_", " "))))
    row("Feed: level kept (mm) and services that waited for it", lambda s: _feed_text(s))
    row("Rate the batch was released at (kg/h)", lambda s: _v(s["feed"]["rate_kg_h"], 0) if s["feed"]["rate_kg_h"] is not None else "the whole batch")
    row("Attempts (overlap limit: end, strokes)", lambda s: tex("; ".join(_limit_text(a) for a in s["attempts"])))
    row("Largest overlap reached (of the smaller radius)", lambda s: _v(s["attempts"][-1]["max_overlap_reached"], 3))
    row("Strokes, steps ($10^6$)", lambda s: f"{s['strokes']}, {num(s['steps'] / 1e6, 2)}")
    row("Simulated time (s)", lambda s: _v(s["simulated_s"], 2))
    row("Mass fed and passed (kg)", lambda s: f"{num(s['mass_fed_kg'], 3)} and {num(s['mass_passed_kg'], 3)}")
    row("Last discharge (stroke); mass per stroke up to it (kg)", lambda s: f"{_last_discharge(s['series'], batch_kg)}; {_v(_kg_per_stroke(s, batch_kg), 3)}")
    row("Spheres and mass held at the end (kg)", lambda s: f"{s['held_spheres']} and {num(s['hold_up_kg'], 3)}")
    row("Spheres and mass that left over the walls (g), never product", lambda s: f"{s['escaped_spheres']} and {num(s['escaped_kg'] * 1e3, 2)}")
    row("Window (first and last stroke)", lambda s: (f"{s['window']['first_stroke']} and {s['window']['last_stroke']}" if s["window"] else DASH))
    row("Power stationary in the window", lambda s: (num(s["power_trend_stationary"]) if s["window"] else DASH))
    row("Window throughput over the set rate (kept up at 0.90 or more)", lambda s: (DASH if s["rate_ratio"] is None else f"{num(s['rate_ratio'], 3)} ({'kept up' if s['kept_up'] else 'held back'})"))
    row("Whole-run throughput (kg/h)", lambda s: _v(s["throughput_whole_run_kg_h"], 0))
    row("Whole-run net power (kW)", lambda s: _v(s["net_power_whole_run_kw"], 3))
    row("Peak number of spheres (pool)", lambda s: f"{s['breakage']['peak_particles']} ({s['capacity_slots']})")
    row("Breakage events and progeny", lambda s: f"{s['breakage']['events']} and {s['breakage']['progeny']}")
    row("Replacements in which the pieces kept load; energy kept (J)", lambda s: f"{s['breakage']['kept_load']}; {num(s['breakage']['kept_load_energy_j'], 1)}")
    row("Spheres broken at the failure overlap (of them, left as fines)", lambda s: f"{s['breakage']['forced_breaks']} ({s['breakage']['forced_fines']})")
    row("Services in which such a sphere could not be replaced", lambda s: str(s["breakage"]["forced_refused"]))
    row("Placements deferred for want of room", lambda s: str(s["breakage"]["deferred_placements"]))
    row("Injected and absorbed energy (J)", lambda s: f"{num(s['breakage']['injected_energy_j'], 1)} and {num(s['breakage']['absorbed_energy_j'], 0)}")
    row("Fines below the smallest sphere (\\%)", lambda s: _v(s["fines_below_minimum_pct"], 1))
    row("Largest product sphere (mm); spheres above the open side", lambda s: f"{_v(s['largest_product_mm'], 1)}; {s['spheres_above_open_side']}")
    row("Mass-balance residual (kg)", lambda s: _sci(s["mass_balance_residual_kg"]))
    return rows


def _case_macros(prefix: str, w: str, p: dict, s: dict, vs: dict, run: dict) -> list[str]:
    """The macros of one run (a case at a point): ``\\dem<prefix><W><Name>``; an absent value defines no macro. ``run`` is the
    document's ``settings`` (the batch and the stroke frequency of every run)."""
    m = p["measured"]
    batch_kg, freq = run["batch_kg"], run["frequency_hz"]
    att = s["attempts"][-1]
    br = s["breakage"]
    pairs = {
        "Qsim": (s["throughput_kg_h"], 0), "QsimSe": (s["throughput_se_kg_h"], 0),
        "Psim": (s["net_power_kw"], 3), "PsimSe": (s["net_power_se_kw"], 3),
        "RRsim": (s["reduction_ratio"], 2), "Dsim": (s["p80_mm"], 1), "Dfifty": (s["p50_mm"], 1),
        "Fsim": (s["fines_below_minimum_pct"], 1), "Esim": (s["specific_energy_j_kg"], 0),
        "Strokes": (s["strokes"], 0), "WinFirst": (s["window"]["first_stroke"] if s["window"] else None, 0),
        "WinLast": (s["window"]["last_stroke"] if s["window"] else None, 0), "WinN": (s["window"]["strokes"] if s["window"] else None, 0),
        "WinAbove": (s["window_strokes_above_overlap_reference"], 0), "Held": (s["held_spheres"], 0), "HoldKg": (s["hold_up_kg"], 2),
        "Passed": (s["mass_passed_kg"], 2), "Peak": (br["peak_particles"], 0), "Events": (br["events"], 0),
        "Deferred": (br["deferred_placements"], 0), "Above": (s["spheres_above_open_side"], 0), "Largest": (s["largest_product_mm"], 1),
        "KeptLoad": (br["kept_load"], 0), "KeptLoadJ": (br["kept_load_energy_j"], 1), "Forced": (br["forced_breaks"], 0),
        "ForcedFines": (br["forced_fines"], 0), "ForcedRefused": (br["forced_refused"], 0), "MaxOverlap": (att["max_overlap_reached"], 3),
        "AbsorbedJ": (br["absorbed_energy_j"], 0), "InjectedJ": (br["injected_energy_j"], 1), "Progeny": (br["progeny"], 0),
        "QwholeSim": (s["throughput_whole_run_kg_h"], 0), "PwholeSim": (s["net_power_whole_run_kw"], 3), "Slots": (s["capacity_slots"], 0),
        "SimTime": (s["simulated_s"], 1), "Steps": (None if s["steps"] is None else s["steps"] / 1e6, 2),
        "KgStroke": (_kg_per_stroke(s, batch_kg), 3), "LastDischarge": (_last_discharge(s["series"], batch_kg), 0),
        "KgStrokeWindow": (None if s["throughput_kg_h"] is None else s["throughput_kg_h"] / (3600.0 * freq), 3),
        "Qratio": (None if s["throughput_kg_h"] is None else s["throughput_kg_h"] / m["throughput_kg_h"], 2),
        "Eratio": (None if s["specific_energy_j_kg"] is None else s["specific_energy_j_kg"] / m["specific_energy_j_kg"], 2),
        "Pratio": (None if s["net_power_kw"] is None else s["net_power_kw"] / m["net_power_kw"], 2),
        "ErrQsim": (None if vs["throughput"]["relative_error"] is None else 100 * vs["throughput"]["relative_error"], 0),
        "ErrQsimAbs": (None if vs["throughput"]["relative_error"] is None else abs(100 * vs["throughput"]["relative_error"]), 0),
        "ErrPsim": (None if vs["net_power"]["relative_error"] is None else 100 * vs["net_power"]["relative_error"], 1),
        "ErrPsimAbs": (None if vs["net_power"]["relative_error"] is None else abs(100 * vs["net_power"]["relative_error"]), 1),
        "ErrRRsim": (None if vs["reduction_ratio"]["relative_error"] is None else 100 * vs["reduction_ratio"]["relative_error"], 1),
        "ErrRRsimAbs": (None if vs["reduction_ratio"]["relative_error"] is None else abs(100 * vs["reduction_ratio"]["relative_error"]), 1),
        "EdgeQ": (vs["throughput"]["edge_distance_se"], 1), "EdgeP": (vs["net_power"]["edge_distance_se"], 1),
        "LevelMm": (s["feed"]["level_height_mm"], 1), "Waits": (s["level_waits"], 0), "RateKgH": (s["feed"]["rate_kg_h"], 0),
        "Pending": (s["pending_kg"], 3),
        "Escaped": (s["escaped_spheres"], 0), "EscapedG": (s["escaped_kg"] * 1e3, 2), "RateRatio": (s["rate_ratio"], 3),
        "HoldMaxKg": (max(s["series"]["hold_up_kg"]) if s.get("series") and s["series"].get("hold_up_kg") else None, 2),
    }
    out = [f"\\newcommand{{\\dem{prefix}{w}{k}}}{{{val:.{nd}f}}}" for k, (val, nd) in pairs.items() if val is not None]
    out.append(f"\\newcommand{{\\dem{prefix}{w}Status}}{{{STATUS_WORD.get(s['status'], s['status'].replace('_', ' '))}}}")
    out.append(f"\\newcommand{{\\dem{prefix}{w}Att}}{{{len(s['attempts'])}}}")
    for q, word in (("throughput", "Q"), ("net_power", "P"), ("reduction_ratio", "RR")):
        v = vs[q]
        out.append(f"\\newcommand{{\\dem{prefix}{w}Dec{word}}}{{{v['verdict'].replace('_', ' ')}}}")
        if v["resolved"] is not None:
            out.append(f"\\newcommand{{\\dem{prefix}{w}Res{word}}}{{{'resolved' if v['resolved'] else 'not resolved'}}}")
    return out


def tab_dem_results() -> None:
    """The result tables and macros of the laboratory jaw, read from the committed document of the contract dem-run: the runs of
    the three cases, the sides, the population balance, the decisions of the five pairs, the model of each case and the limits."""
    d = _dem()
    pts = d["points"]
    names = {p["id"]: p["id"].replace("-", "/") for p in pts}
    head = ["Quantity"] + [r"$" + names[p["id"]] + r"$~mm" for p in pts]
    spec3 = "@{}L{0.34\\textwidth} L{0.19\\textwidth} L{0.19\\textwidth} L{0.19\\textwidth}@{}"
    # --- the runs of each case ------------------------------------------------------------------------------------------
    write("tab-dem-runs", tabular(spec3, head, _runs_rows(pts, "simulation", d["settings"]["batch_kg"])))
    write("tab-dem-runs-second", tabular(spec3, head, _runs_rows(pts, "second_case", d["settings"]["batch_kg"])))
    write("tab-dem-runs-third", tabular(spec3, head, _runs_rows(pts, "third_case", d["settings"]["batch_kg"])))

    # --- the sides ------------------------------------------------------------------------------------------------------
    srows = []
    for p in pts:
        m, b = p["measured"], p["population_balance"]
        runs = [p[k] for k in CASE_BLOCKS]
        band = b["band"]
        nm = r"$" + names[p["id"]] + r"$"

        def dag(s: dict, key: str) -> str:        # a value of a run that did not complete carries a dagger
            return "" if s[key] is None or s["status"] == "complete" else r"$^{\dagger}$"

        # the third case's throughput: imposed by its feed when the chamber kept up with the rate, held back by the level otherwise
        imp = {True: r"$^{\ddagger}$", False: r"$^{\S}$"}
        srows.append([nm, "throughput (kg/h)", _v(m["throughput_kg_h"], 1)]
                     + [_pm(s["throughput_kg_h"], s["throughput_se_kg_h"], 0) + (imp[bool(s["kept_up"])] if i == 2 and s["throughput_kg_h"] is not None else "") for i, s in enumerate(runs)]
                     + [_v(b["throughput_kg_h"], 0)])
        srows.append(["", "net power (kW)", _v(m["net_power_kw"], 3)] + [_pm(s["net_power_kw"], s["net_power_se_kw"], 3) for s in runs] + [DASH])
        srows.append(["", "specific energy (J/kg)", _v(m["specific_energy_j_kg"], 0)] + [_v(s["specific_energy_j_kg"], 0) for s in runs] + [DASH])
        for key, label, nd in (("p80_mm", "$P_{80}$ (mm)", 2), ("p50_mm", "$P_{50}$ (mm)", 2), ("reduction_ratio", "reduction ratio", 2)):
            srows.append(["", label, _v(m[key], nd)] + [_v(s[key], nd) + dag(s, key) for s in runs] + [_rng(b[key], band[key], nd)])
    write("tab-dem-sides", tabular("@{}l l r r r r r@{}", ["Point (mm)", "Quantity", "Measured", "Particle simulation", "Second case",
                                                            "Third case", "Population balance [spread]"], srows))

    # --- the population balance -----------------------------------------------------------------------------------------
    prow = []

    def prow_add(label, fn):
        prow.append([label] + [fn(p) for p in pts])

    prow_add("Median fracture energy $E_{50}$ at the class mean size (J/kg)", lambda p: _v(p["population_balance"]["e50_j_kg"], 1))
    prow_add(r"Ore competence $A\times b$", lambda p: _v(p["population_balance"]["ore_axb"], 1))
    prow_add("Specific energy $E_{cs}$ (kWh/t) and $t_{10}$ (\\%)", lambda p: f"{num(p['population_balance']['specific_energy_kwh_t'], 3)} and {num(p['population_balance']['t10_pct'], 1)}")
    prow_add("Feed-size factor $k_{\\mathrm F}$ and throw factor $k_{\\mathrm T}$", lambda p: f"{num(p['population_balance']['capacity']['feed_factor'], 3)} and {num(p['population_balance']['capacity']['throw_factor'], 3)}")
    prow_add("Volume per hour $V_h$ (m$^3$/h) and critical speed (rpm)", lambda p: f"{num(p['population_balance']['capacity']['volumetric_m3_h'], 3)} and {num(p['population_balance']['capacity']['critical_speed_rpm'], 0)}")
    prow_add("Capacity (kg/h)", lambda p: _v(p["population_balance"]["throughput_kg_h"], 0))
    prow_add("Analytic $F_{80}$ (mm)", lambda p: _v(p["population_balance"]["f80_mm"], 2))
    prow_add("Bond energy per unit of work index $w_{\\mathrm B}$", lambda p: _v(p["population_balance"]["bond_kwh_t_per_wi"], 4))
    prow_add("Work index implied by the measured energy at the predicted sizes $W_i^{\\ast}$ (kWh/t)", lambda p: _v(p["population_balance"]["implied_work_index_kwh_t"], 2))
    prow_add("Work index implied at the measured sizes (kWh/t)", lambda p: _v(p["measured"]["implied_work_index_kwh_t"], 2))
    prow_add("Flags of the engine", lambda p: tex("; ".join(p["population_balance"]["flags"]) or "none"))
    write("tab-dem-pb", tabular(spec3, head, prow))

    # --- the decisions --------------------------------------------------------------------------------------------------
    pairs_in_order = list(FIRST_PAIRS) + [SECOND_PAIR, THIRD_PAIR]
    n_all = len(pts) * len(pairs_in_order) * len(QUANTITY_NAME)
    bands = d["bands"]
    dec_head = r"Point & Sides & Quantity & First & Second & Error (\%) & Decision & Basis & Resolved & Held out \\"
    lines = [r"\begingroup\scriptsize",
             r"\setlength{\tabcolsep}{4pt}",
             r"\begin{longtable}{@{}l l l r r r l L{0.12\textwidth} l l@{}}",
             r"\caption{The $" + str(n_all) + r"$ decisions of the laboratory jaw, read from the committed document: for each operating point, each pair of sides "
             r"and each quantity (the bands are $" + f"{100 * bands['throughput_relative']:g}" + r"$ percent for the throughput, $" + f"{100 * bands['net_power_relative']:g}"
             + r"$ for the net power and $" + f"{100 * bands['reduction_ratio_relative']:g}" + r"$ for the reduction ratio RR; sides: sim is the particle simulation of the "
             r"product's case, cal the second case, a calibration of the open side, fed the third case, a calibration that releases the batch at the measured throughput, "
             r"meas the measurement, pb the population balance), the two values (the first side "
             r"against the second), the relative error of Equation~\eqref{eq:proto-band}, the decision (the third case's throughput is imposed by its feed, or held back when the level held the feed back and the chamber "
             r"did not take the set rate, Equation~\eqref{eq:dem-rate-ratio}; no band decides either and its relative error is stated for the reader), "
             r"the basis of a decision that is not compared, imposed or held back, for a decision that "
             r"rests on a steady window whether it is resolved (the nearer band edge more than two standard errors from the window mean) with that distance in standard "
             r"errors, and whether the quantity is held out of every input of its case. Generated from \texttt{jaw-lab.json}.}\label{tab:dem-decisions}\\",
             r"\toprule", dec_head, r"\midrule", r"\endfirsthead",
             r"\multicolumn{10}{@{}l}{\footnotesize Table~\thetable{} (continued)}\\", r"\toprule", dec_head, r"\midrule", r"\endhead",
             r"\bottomrule", r"\endfoot"]
    counts = {pair: {"met": 0, "not met": 0, "not compared": 0, "imposed": 0, "held_back": 0, "unresolved": 0, "held_out": 0} for pair in pairs_in_order}
    for p in pts:
        for pair in pairs_in_order:
            for q, (qn, unit, nd) in QUANTITY_NAME.items():
                v = p["verdicts"][pair][q]
                counts[pair][v["verdict"]] += 1
                counts[pair]["held_out"] += int(v["held_out"])
                counts[pair]["unresolved"] += int(v["verdict"] == "met" and v["resolved"] is False)
                res = DASH if v["resolved"] is None else ("yes" if v["resolved"] else "no") + (f" ({num(v['edge_distance_se'], 1)})" if v["edge_distance_se"] is not None else "")
                lines.append(" & ".join([r"$" + names[p["id"]] + r"$", SIDE_SHORT[pair], {"throughput": "throughput", "net_power": "power", "reduction_ratio": "RR"}[q], _v(v["first"], nd), _v(v["second"], nd),
                                         _v(None if v["relative_error"] is None else 100 * v["relative_error"], 1),
                                         tex(v["verdict"].replace("verdict", "decision").replace("_", " ")), tex((v["basis"] or "").replace("_", " ")) or DASH, res,
                                         "yes" if v["held_out"] else "no"]) + r" \\")
    lines += [r"\end{longtable}", r"\endgroup"]
    write("tab-dem-decisions", "\n".join(lines))

    # --- the model of each case -----------------------------------------------------------------------------------------
    m1, m2, m3 = d["model"], d["second_case"]["model"], d["third_case"]["model"]

    def mrow(label, fn):
        return [label, fn(m1), fn(m2), fn(m3)]

    def feed_rate(m: dict) -> str:
        r = m["feed_rate"]
        return "the whole batch" if r is None else ("the measured throughput of the feed class" if r == "measured" else f"{3600 * r:g} kg/h")

    fo_classes = lambda m: "; ".join(f"{tex(c['size_class'])}: {c['largest']:.3f}" for c in m["failure_overlap"]["per_class"])  # noqa: E731
    mrows = [
        mrow("Settings of the package", lambda m: r"\texttt{" + tex(m["package_settings"]).replace(r"\_", r"\_\allowbreak{}") + "}"),
        mrow("Contact", lambda m: "the single-particle curve (Fig.~6a)" if m["contact"]["name"] == "fig6a" else "the tabulated moduli (Table 3)"),
        mrow(r"Effective modulus $Y^{\ast}$, ore on steel (Pa)", lambda m: "$" + _sci_math(m["contact"]["e_star_ore_steel_pa"]) + "$"),
        mrow(r"Effective modulus $Y^{\ast}$, ore on ore (Pa)", lambda m: "$" + _sci_math(m["contact"]["e_star_ore_ore_pa"]) + "$"),
        mrow(r"Fraction of the parent's load the pieces may keep, $r_{\mathrm{ld}}$", lambda m: f"{m['retained_load_fraction']:g}"),
        mrow(r"Failure overlap $\varepsilon_{\mathrm{fail}}$ (of the radius); tests", lambda m: f"{m['failure_overlap']['value']:.3f}; {m['failure_overlap']['n_tests']}"),
        mrow("Largest test overlap per size class (of the radius)", fo_classes),
        mrow("How the batch is fed", lambda m: "by level, one layer at a time" if m["feed"] == "by_level" else "at once"),
        mrow("Level kept (fraction of the height of the plates)", lambda m: DASH if m["feed_level"] is None else f"{m['feed_level']:g}"),
        mrow("Rate the batch is released at", feed_rate),
        mrow("Throw at the bottom edge (mm)", lambda m: f"{m['throw_mm']:g}"),
        mrow("Open side (mm)", lambda m: f"{m['open_side_mm']:g}"),
        mrow("Nip angle (degrees)", lambda m: f"{m['nip_angle_deg']:g}"),
        mrow("Time step (s)", lambda m: "$" + _sci_math(m["time_step_s"]) + "$"),
        mrow("Interval between services (s)", lambda m: "$" + _sci_math(m["service_interval_s"]) + "$"),
    ]
    for r in mrows:                                     # a calibration's value that differs from the product's case carries a mark
        for j in (2, 3):
            if r[j] != r[1]:
                r[j] += r"$^{\ast}$"
    write("tab-dem-model", tabular("@{}L{0.28\\textwidth}L{0.21\\textwidth} L{0.21\\textwidth} L{0.21\\textwidth}@{}",
                                   ["Quantity", "The product's case", "The second case", "The third case"], mrows))

    # --- the limits -----------------------------------------------------------------------------------------------------
    limit_name = {"feed_protocol_not_stated": "How the batch was fed is not stated", "plates_toothed_modelled_flat": "The plates are toothed and are modelled flat",
                  "throw_reference_not_stated": "Where the throw is measured is not stated", "nip_angle_assumed": "No nip angle is printed, one is assumed, and the drawn chamber is another",
                  "spheres": "The particles are spheres"}
    lrows = [[limit_name[x["code"]], r"\texttt{" + breakable(tex(x["code"])) + "}", tex(x["source"])] for x in d["limits"]]
    write("tab-dem-limits", tabular("@{}L{0.22\\textwidth} L{0.20\\textwidth} L{0.52\\textwidth}@{}", ["What the comparison cannot settle", "Code in the document", "Source, as the document states it"], lrows))

    # --- macros ---------------------------------------------------------------------------------------------------------
    geo = next((p["simulation"]["replay"]["geometry"] for p in pts if p["simulation"].get("replay")), None)
    first_counts = {k: sum(counts[pair][k] for pair in FIRST_PAIRS) for k in ("met", "not met", "not compared", "unresolved")}
    sec = counts[SECOND_PAIR]
    thi = counts[THIRD_PAIR]
    freq = d["settings"]["frequency_hz"]
    mac = [f"\\newcommand{{\\demPbDepthMm}}{{{1e3 * pts[0]['population_balance']['capacity']['depth_m']:.1f}}}",
           f"\\newcommand{{\\demEngineA}}{{{ENGINE_A:g}}}",
           f"\\newcommand{{\\demOreA}}{{{d['ore']['a_max_percent']:g}}}",
           f"\\newcommand{{\\demDecAll}}{{{n_all}}}",
           f"\\newcommand{{\\demDecPerPoint}}{{{len(pairs_in_order) * len(QUANTITY_NAME)}}}",
           f"\\newcommand{{\\demDecFirstAll}}{{{first_counts['met'] + first_counts['not met'] + first_counts['not compared']}}}",
           f"\\newcommand{{\\demDecMet}}{{{first_counts['met']}}}", f"\\newcommand{{\\demDecNotMet}}{{{first_counts['not met']}}}",
           f"\\newcommand{{\\demDecNotComp}}{{{first_counts['not compared']}}}", f"\\newcommand{{\\demDecUnresolved}}{{{first_counts['unresolved']}}}",
           f"\\newcommand{{\\demDecSecAll}}{{{sec['met'] + sec['not met'] + sec['not compared']}}}",
           f"\\newcommand{{\\demDecSecMet}}{{{sec['met']}}}", f"\\newcommand{{\\demDecSecNotMet}}{{{sec['not met']}}}",
           f"\\newcommand{{\\demDecSecNotComp}}{{{sec['not compared']}}}", f"\\newcommand{{\\demDecSecHeldOut}}{{{sec['held_out']}}}",
           f"\\newcommand{{\\demDocVersion}}{{{d['engine_version']}}}", f"\\newcommand{{\\demSeed}}{{{d['seed']}}}",
           f"\\newcommand{{\\demDocState}}{{{d['state']}}}", f"\\newcommand{{\\demRunsAll}}{{{len(CASE_BLOCKS) * len(pts)}}}",
           f"\\newcommand{{\\demRunsIncomplete}}{{{len(d['incomplete'])}}}",
           f"\\newcommand{{\\demEscapedAll}}{{{sum(p[k]['escaped_spheres'] for p in pts for k in CASE_BLOCKS)}}}",
           f"\\newcommand{{\\demEscapedAllG}}{{{sum(p[k]['escaped_kg'] for p in pts for k in CASE_BLOCKS) * 1e3:.2f}}}",
           f"\\newcommand{{\\demEscapedRuns}}{{{sum(1 for p in pts for k in CASE_BLOCKS if p[k]['escaped_spheres'] > 0)}}}",
           f"\\newcommand{{\\demRunsComplete}}{{{len(CASE_BLOCKS) * len(pts) - len(d['incomplete'])}}}",
           f"\\newcommand{{\\demDecThirdAll}}{{{thi['met'] + thi['not met'] + thi['not compared'] + thi['imposed'] + thi['held_back']}}}",
           f"\\newcommand{{\\demDecThirdHeldBack}}{{{thi['held_back']}}}",
           f"\\newcommand{{\\demDecThirdImposed}}{{{thi['imposed']}}}", f"\\newcommand{{\\demDecThirdMet}}{{{thi['met']}}}",
           f"\\newcommand{{\\demDecThirdNotMet}}{{{thi['not met']}}}", f"\\newcommand{{\\demDecThirdNotComp}}{{{thi['not compared']}}}",
           f"\\newcommand{{\\demDecThirdHeldOut}}{{{thi['held_out']}}}",
           f"\\newcommand{{\\demFeedLevel}}{{{m1['feed_level']:g}}}",
           *_replay_range_macros(pts),
           f"\\newcommand{{\\demWaitsAll}}{{{sum(p[k]['level_waits'] or 0 for p in pts for k in CASE_BLOCKS)}}}",
           f"\\newcommand{{\\demDt}}{{{_sci_math(m1['time_step_s'])}}}",
           f"\\newcommand{{\\demStepsStroke}}{{{_sci_math(1.0 / (freq * m1['time_step_s']), 2)}}}",
           f"\\newcommand{{\\demServiceSteps}}{{{round(m1['service_interval_s'] / m1['time_step_s'])}}}",
           f"\\newcommand{{\\demServiceInterval}}{{{_sci_math(m1['service_interval_s'])}}}",
           f"\\newcommand{{\\demOverlapLimit}}{{{d['settings']['overlap_ladder'][0]:g}}}",
           f"\\newcommand{{\\demOverlapRungs}}{{{len(d['settings']['overlap_ladder'])}}}"]
    if geo is not None:
        mac.append(f"\\newcommand{{\\demPlateHeight}}{{{geo['swing_pivot_mm'][1]:.1f}}}")
    for pair in pairs_in_order:
        for k, word in (("met", "Met"), ("not met", "NotMet"), ("not compared", "NotComp")):
            mac.append(f"\\newcommand{{\\demDec{PAIR_WORD[pair]}{word}}}{{{counts[pair][k]}}}")
    for p in pts:
        w = POINT_WORD[p["id"]]
        m, s, b = p["measured"], p["simulation"], p["population_balance"]
        vp = p["verdicts"]["population_balance_vs_measured"]
        mac += _case_macros("", w, p, s, p["verdicts"]["simulation_vs_measured"], d["settings"])
        mac += _case_macros("Sec", w, p, p["second_case"], p["verdicts"][SECOND_PAIR], d["settings"])
        mac += _case_macros("Third", w, p, p["third_case"], p["verdicts"][THIRD_PAIR], d["settings"])
        pairs = {
            "Qmeas": (m["throughput_kg_h"], 0), "Qpb": (b["throughput_kg_h"], 0), "Pmeas": (m["net_power_kw"], 3),
            "RRmeas": (m["reduction_ratio"], 2), "RRpb": (b["reduction_ratio"], 2),
            "Dmeas": (m["p80_mm"], 1), "Dpb": (b["p80_mm"], 1), "DpbLo": (b["band"]["p80_mm"][0], 1), "DpbHi": (b["band"]["p80_mm"][1], 1),
            "Emeas": (m["specific_energy_j_kg"], 0),
            "Wi": (b["implied_work_index_kwh_t"], 1), "WiMeas": (m["implied_work_index_kwh_t"], 1), "Axb": (b["ore_axb"], 0), "Esub": (b["e50_j_kg"], 1),
            "FeightyMm": (p["feed_f80_mm"], 2),
            "KgStrokeMeas": (m["throughput_kg_h"] / (3600.0 * freq), 3),
            "PaperP": (_paper(p, "net_power_kw"), 2), "PaperQ": (_paper(p, "throughput_kg_h"), 0),
            "PaperPerr": (None if _paper(p, "net_power_kw") is None else 100 * (_paper(p, "net_power_kw") / m["net_power_kw"] - 1), 1),
            "PaperQerr": (None if _paper(p, "throughput_kg_h") is None else 100 * (_paper(p, "throughput_kg_h") / m["throughput_kg_h"] - 1), 0),
            "PaperQratio": (None if _paper(p, "throughput_kg_h") is None or s["throughput_kg_h"] is None else s["throughput_kg_h"] / _paper(p, "throughput_kg_h"), 1),
            "TtenEng": (b["t10_pct"], 2),
            "TtenOreA": (d["ore"]["a_max_percent"] * (1 - math.exp(-(b["ore_axb"] / d["ore"]["a_max_percent"]) * b["specific_energy_kwh_t"])), 2),
            "PbQerrAbs": (None if vp["throughput"]["relative_error"] is None else abs(100 * vp["throughput"]["relative_error"]), 1),
            "PbRRerrAbs": (None if vp["reduction_ratio"]["relative_error"] is None else abs(100 * vp["reduction_ratio"]["relative_error"]), 1),
            "ErrQpb": (None if vp["throughput"]["relative_error"] is None else 100 * vp["throughput"]["relative_error"], 1),
            "ErrRRpb": (None if vp["reduction_ratio"]["relative_error"] is None else 100 * vp["reduction_ratio"]["relative_error"], 1),
        }
        for k, (val, nd) in pairs.items():
            if val is not None:
                mac.append(f"\\newcommand{{\\dem{w}{k}}}{{{val:.{nd}f}}}")
        # how much of the distance between the product's case and the measurement the second case covers [percent]
        c2 = p["second_case"]
        for k, a, b, meas in (("GapQPct", s["throughput_kg_h"], c2["throughput_kg_h"], m["throughput_kg_h"]),
                              ("GapEPct", s["specific_energy_j_kg"], c2["specific_energy_j_kg"], m["specific_energy_j_kg"])):
            if a is not None and b is not None and a != meas:
                mac.append(f"\\newcommand{{\\demSec{w}{k}}}{{{100 * (a - b) / (a - meas):.0f}}}")
    # the largest overlap of the product's case over the failure overlap of its model (a sphere passes it until the next service)
    over = max(p["simulation"]["attempts"][-1]["max_overlap_reached"] for p in pts) - m1["failure_overlap"]["value"]
    mac.append(f"\\newcommand{{\\demMaxOverlapExcess}}{{{math.ceil(1e3 * max(over, 0.0)) / 1e3:.3f}}}")   # rounded up: the text says "within"
    write("numbers-dem-results", "\n".join(mac))


TABULATED_MET = {("simulation_vs_measured", "63-52", "net_power"), ("simulation_vs_measured", "16-13.2", "net_power"),
                 ("population_balance_vs_measured", "31.5-26.5", "reduction_ratio")}   # the decisions the text names as met


def numbers_dem_tabulated() -> None:
    """The macros of the laboratory-jaw runs with the contact stiffness the paper tabulates and the replacement without the two
    bounds (the package's settings ``released``, run with a ladder of two overlap limits), read from the archived document of
    those runs (``data/dem-jaw-lab-tabulated-contact.json``, contract dem-run 1): ``\\demTabulated<W><Name>``. The text sets the
    runs of the case against them, so no number of theirs is typed. An absent value defines no macro."""
    d = _json(ROOT / TABULATED_COPY)
    ladder = d["settings"]["overlap_ladder"]
    if len(ladder) != 2:
        raise SystemExit(f"{TABULATED_COPY}: the text describes a ladder of two overlap limits, the document has {ladder}")
    freq = d["settings"]["frequency_hz"]
    mac = [f"\\newcommand{{\\demTabulatedLimit}}{{{ladder[0]:g}}}", f"\\newcommand{{\\demTabulatedLimitRelaxed}}{{{ladder[1]:g}}}"]
    met, n_all, sim_met = set(), 0, 0
    for p in d["points"]:
        w = POINT_WORD[p["id"]]
        s, b = p["simulation"], p["population_balance"]
        for pair, group in p["verdicts"].items():
            for q, v in group.items():
                n_all += 1
                if v["verdict"] == "met":
                    met.add((pair, p["id"], q))
                    sim_met += pair == "simulation_vs_measured"
        vs, vp = p["verdicts"]["simulation_vs_measured"], p["verdicts"]["population_balance_vs_measured"]
        pairs = {
            "Q": (s["throughput_kg_h"], ".0f"), "P": (s["net_power_kw"], ".3f"), "E": (s["specific_energy_j_kg"], ".0f"),
            "D": (s["p80_mm"], ".1f"), "RR": (s["reduction_ratio"], ".2f"),
            "WinN": (s["window"]["strokes"] if s["window"] else None, ".0f"), "WinAbove": (s["window_strokes_above_overlap_reference"], ".0f"),
            "StrokesFirst": (s["attempts"][0]["strokes"], ".0f"), "StrokesRelaxed": (s["attempts"][-1]["strokes"], ".0f"),
            "ErrP": (None if vs["net_power"]["relative_error"] is None else 100 * vs["net_power"]["relative_error"], "+.1f"),
            "RRpb": (b["reduction_ratio"], ".2f"),
            "ErrRRpb": (None if vp["reduction_ratio"]["relative_error"] is None else 100 * vp["reduction_ratio"]["relative_error"], "+.1f"),
        }
        for k, (val, fmt) in pairs.items():
            if val is not None:
                mac.append(f"\\newcommand{{\\demTabulated{w}{k}}}{{{format(val, fmt)}}}")
        mac.append(f"\\newcommand{{\\demTabulated{w}StatusFirst}}{{{STATUS_WORD[s['attempts'][0]['status']]}}}")
        mac.append(f"\\newcommand{{\\demTabulated{w}Status}}{{{STATUS_WORD[s['status']]}}}")
    if met != TABULATED_MET:
        raise SystemExit(f"{TABULATED_COPY}: the text names the decisions met as {sorted(TABULATED_MET)}, the document has {sorted(met)}")
    dt = d["points"][0]["simulation"]["time_step_s"]
    mac += [f"\\newcommand{{\\demTabulatedDecAll}}{{{n_all}}}", f"\\newcommand{{\\demTabulatedDecMet}}{{{len(met)}}}",
            f"\\newcommand{{\\demTabulatedDecSimMeasMet}}{{{sim_met}}}",
            f"\\newcommand{{\\demTabulatedDt}}{{{_sci_math(dt)}}}",
            f"\\newcommand{{\\demTabulatedStepsStroke}}{{{_sci_math(1.0 / (freq * dt), 2)}}}"]
    write("numbers-dem-tabulated", "\n".join(mac))


STUDY_RECORD = DATA / "crushdem-jaw-study.json"
STUDY_CASE_WORD = {"released": "Released", "contact": "Contact", "single_particle": "Single", "open_side_from_product": "Open",
                   "nip_15": "NipLow", "nip_25": "NipHigh"}
STUDY_FEED_WORD = {"63/52": "Coarse", "31.5/26.5": "Mid", "16/13.2": "Fine"}
STUDY_SEED_WORD = {1: "", 2: "SeedTwo", 3: "SeedThree"}
STUDY_VERDICT = {"met": "met", "not met": "not met", "not determined": "none"}


def _study() -> dict | None:
    """The copy of the study record of the package (validation/results/jaw_study.json of crushdem), or None when it is not there."""
    if not STUDY_RECORD.is_file():
        print(f"{STUDY_RECORD.name} is not beside the report: the study tables are not regenerated")
        return None
    return _json(STUDY_RECORD)


def _pct(x: object, nd: int = 0) -> str:
    return DASH if x is None else f"${100 * x:+.{nd}f}$"


def tab_dem_study() -> None:
    """The design of the study, its results run by run and what the two bounds did in each run, with the macros the text reads,
    from the copy of the study record of the package. A value the record does not hold is a dash and defines no macro."""
    rec = _study()
    if rec is None:
        return
    design, settings, runs = rec["design"], rec["settings"], rec["runs"]
    # --- the design -----------------------------------------------------------------------------------------------------
    order = list(design["cases"]) + [e["case"] for e in design.get("extra", []) if e["case"] not in design["cases"]]
    seen: list[str] = []
    for c in order:
        if c not in seen and c in settings:                              # a case of the design with no finished run has no settings in the record
            seen.append(c)
    drows = []
    for c in seen:
        st = settings[c]
        mine = [r for r in runs if r["case"] == c]
        feeds = [f for f in STUDY_FEED_WORD if any(r["feed_class"] == f for r in mine)]
        seeds = sorted({r["seed"] for r in mine})
        drows.append([r"\texttt{" + breakable(tex(c)) + "}",
                      "Fig.~6a" if st["contact"] == "fig6a" else "Table 3",
                      f"{st['retained_load_fraction']:g}",
                      DASH if st["failure_overlap_value"] is None else f"{st['failure_overlap_value']:.3f}",
                      f"{1e3 * st['throw_m']:g}", f"{st['nip_angle_deg']:g}", ", ".join(feeds), ", ".join(str(x) for x in seeds), tex(st["role"])])
    write("tab-dem-study-design", tabular("@{}L{0.15\\textwidth} l r r r r L{0.10\\textwidth} l L{0.27\\textwidth}@{}",
                                           ["Settings", "Contact", r"$r_{\mathrm{ld}}$", r"$\varepsilon_{\mathrm{fail}}$", "$T$ (mm)", r"$\psi_{\mathrm n}$ (deg)",
                                            "Feeds (mm)", "Seeds", "Role in the study"], drows))

    # --- the results and the mechanics, run by run ------------------------------------------------------------------------
    def key(r):
        return (seen.index(r["case"]), list(STUDY_FEED_WORD).index(r["feed_class"]), r["seed"])

    rrows, mrows, mac = [], [], []
    for r in sorted(runs, key=key):
        a, v, pr, br = r["analysis"] or {}, r["verdict"], r["product"] or {}, r["breakage"]
        q, p_w, se_w, e = a.get("throughput_kg_h"), a.get("mean_swing_plate_power_w"), a.get("swing_plate_power_standard_error_w"), a.get("specific_energy_window_j_kg")
        last = r["last_discharge_stroke"]  # a run that stalls strokes on with nothing passing: those strokes are not counted
        kg_stroke = r["series"][last - 1]["passed_kg"] / last if last else None
        label = [r"\texttt{" + breakable(tex(r["case"])) + "}", tex(r["feed_class"]), str(r["seed"])]
        word = lambda name: STUDY_VERDICT.get(v[name]["verdict"], tex(v[name]["verdict"]))  # noqa: E731
        dag = "" if r["status"] == "complete" else r"$^{\dagger}$"  # the window of such a run is the strokes before its stop
        rrows.append(label + [tex(STATUS_WORD.get(r["status"], r["status"].replace("_", " "))) + f" ({r['strokes']})" + dag,
                              _v(q, 0), _pct(v["throughput"].get("relative_error")), word("throughput"),
                              DASH if p_w is None else (f"{num(p_w / 1e3, 3)}" + ("" if se_w is None else f" $\\pm$ {num(se_w / 1e3, 3)}")),
                              _pct(v["net_power"].get("relative_error")), word("net_power"),
                              _v(e, 0), _pct(v["specific_energy"].get("relative_error_window")),
                              _v(pr.get("d80_mm"), 1), DASH if pr.get("mass_fraction_above_13_2_mm") is None else num(100 * pr["mass_fraction_above_13_2_mm"], 1)])
        mrows.append(label + [_v(r["max_overlap_reached"], 3), _v(kg_stroke, 3), str(br["peak_particles"]), str(br["n_events"]),
                              f"{br['n_retained_load']}; {num(br['retained_energy_j'], 1)}", f"{br['n_failure_breaks']} ({br['n_failure_fines']})",
                              str(br["n_failure_refused"]), str(br["n_deferred_placement"]), f"{num(br['injected_energy_j'], 1)}; {num(br['absorbed_energy_j'], 0)}"])
        w = "Study" + STUDY_CASE_WORD.get(r["case"], "Other") + STUDY_FEED_WORD[r["feed_class"]] + STUDY_SEED_WORD.get(r["seed"], f"Seed{r['seed']}")
        vals = {"Q": (q, 0), "P": (None if p_w is None else p_w / 1e3, 3), "E": (e, 0), "Dp": (pr.get("d80_mm"), 1),
                "Qerr": (None if v["throughput"].get("relative_error") is None else 100 * v["throughput"]["relative_error"], 0),
                "Perr": (None if v["net_power"].get("relative_error") is None else 100 * v["net_power"]["relative_error"], 0),
                "Eerr": (None if v["specific_energy"].get("relative_error_window") is None else 100 * v["specific_energy"]["relative_error_window"], 0),
                "Strokes": (r["strokes"], 0), "LastDischarge": (last, 0), "KgStroke": (kg_stroke, 3), "MaxOv": (r["max_overlap_reached"], 3),
                "Kept": (br["n_retained_load"], 0), "Forced": (br["n_failure_breaks"], 0), "Deferred": (br["n_deferred_placement"], 0),
                "Events": (br["n_events"], 0),
                "Above": (None if pr.get("mass_fraction_above_13_2_mm") is None else 100 * pr["mass_fraction_above_13_2_mm"], 1)}
        mac += [f"\\newcommand{{\\dem{w}{k}}}{{{val:.{nd}f}}}" for k, (val, nd) in vals.items() if val is not None]
        mac.append(f"\\newcommand{{\\dem{w}Status}}{{{STATUS_WORD.get(r['status'], r['status'].replace('_', ' '))}}}")
    write("tab-dem-study-results", tabular("@{}L{0.15\\textwidth} l r l r r l r r l r r r r@{}",
                                            ["Settings", "Feed", "Seed", "End (strokes)", "$Q$ (kg/h)", "err (\\%)", "", r"$\bar P$ (kW)", "err (\\%)", "",
                                             "$E$ (J/kg)", "err (\\%)", "$P_{80}$", "$>13.2$ (\\%)"], rrows))
    write("tab-dem-study-mechanics", tabular("@{}L{0.15\\textwidth} l r r r r r r r r r r@{}",
                                              ["Settings", "Feed", "Seed", "Largest overlap", "kg/stroke", "Peak spheres", "Events", "Kept load; J",
                                               "At $\\varepsilon_{\\mathrm{fail}}$ (fines)", "Refused", "Deferred", "Injected; absorbed (J)"], mrows))

    # --- the spheres the runs that did not complete still held (the record's held: where each is and what it touches) ------
    hrows, where = [], {"hopper": 0, "throat": 0, "chamber": 0}
    for h in rec.get("held", []):
        w = "Held" + STUDY_CASE_WORD.get(h["case"], "Other") + STUDY_FEED_WORD[h["feed_class"]] + STUDY_SEED_WORD.get(h["seed"], f"Seed{h['seed']}")
        sp = h["spheres"]
        mine = {k: sum(s["region"] == k for s in sp) for k in where}
        for k in where:
            where[k] += mine[k]
        run = next((r for r in runs if (r["case"], r["feed_class"], r["seed"]) == (h["case"], h["feed_class"], h["seed"])), None)
        held_kg = None if run is None else run["series"][h["stroke"] - 1]["hold_up_kg"]      # the mass held, from the run's own series
        for j, s in enumerate(sp):
            label = ([r"\texttt{" + breakable(tex(h["case"])) + "}", tex(h["feed_class"]), str(h["seed"]),
                      tex(STATUS_WORD.get(h["run"]["status"], h["run"]["status"].replace("_", " "))) + f" ({h['run']['strokes']})", str(h["stroke"])]
                     if j == 0 else [""] * 5)
            hrows.append(label + [num(s["diameter_mm"], 1), num(s["x_mm"], 1), num(s["y_mm"], 1), num(s["z_mm"], 1), num(s["above_pivot_mm"], 0),
                                  tex(s["region"]), tex(", ".join(t.replace("_", " ") for t in s["touches"]) or "nothing")])
        vals = {"N": (len(sp), 0), "Hopper": (mine["hopper"], 0), "Throat": (mine["throat"], 0), "Chamber": (mine["chamber"], 0),
                "Stroke": (h["stroke"], 0), "LastDischarge": (h["last_discharge_stroke"], 0),
                "RecordedStrokes": (h["stroke"] - h["first_stroke"], 0), "Kg": (held_kg, 2), "PendingKg": (h["pending_kg"], 2),
                "Passed": (h["passed_kg"], 2), "Moved": (h["moved_mm"], 2), "PivotZ": (h["pivot_z_mm"], 1)}
        if sp:
            lowest = min(s["above_pivot_mm"] for s in sp)
            vals.update({"Dmin": (min(s["diameter_mm"] for s in sp), 1), "Dmax": (max(s["diameter_mm"] for s in sp), 1),
                         "AboveMin": (lowest, 0), "AboveMax": (max(s["above_pivot_mm"] for s in sp), 0),
                         "BelowMax": (max(0.0, -lowest), 0),                               # how far the lowest sphere reaches below the pivot
                         "Zmin": (min(s["z_mm"] for s in sp), 0), "Zmax": (max(s["z_mm"] for s in sp), 0)})
        mac += [f"\\newcommand{{\\dem{w}{k}}}{{{val:.{nd}f}}}" for k, (val, nd) in vals.items() if val is not None]
    if hrows:
        write("tab-dem-held", tabular("@{}L{0.14\\textwidth} l r l r r r r r r l L{0.20\\textwidth}@{}",
                                       ["Settings", "Feed", "Seed", "End (strokes)", "Read at stroke", "Sphere (mm)", "$x$ (mm)", "$y$ (mm)", "$z$ (mm)",
                                        "Above the pivot (mm)", "Where", "Touches"], hrows))
    stalled = sum(r["status"] == "stalled" for r in runs)
    mac += [f"\\newcommand{{\\demHeldRuns}}{{{len(rec.get('held', []))}}}", f"\\newcommand{{\\demHeldSpheres}}{{{sum(where.values())}}}",
            f"\\newcommand{{\\demHeldInHopper}}{{{where['hopper']}}}", f"\\newcommand{{\\demHeldInThroat}}{{{where['throat']}}}",
            f"\\newcommand{{\\demHeldInChamber}}{{{where['chamber']}}}",
            *([f"\\newcommand{{\\demHeldMovedMax}}{{{max(h['moved_mm'] for h in rec['held'] if h['moved_mm'] is not None):.2f}}}"]
              if any(h["moved_mm"] is not None for h in rec.get("held", [])) else []),
            f"\\newcommand{{\\demStudyStalled}}{{{stalled}}}", f"\\newcommand{{\\demStudyComplete}}{{{sum(r['status'] == 'complete' for r in runs)}}}"]

    # --- the runs of the coarsest feed with and without the two rules of the replacement, and the power after a stall ------
    coarse = [r for r in runs if STUDY_FEED_WORD.get(r["feed_class"]) == "Coarse"]
    ruled = [r for r in coarse if settings[r["case"]]["retained_load_fraction"] > 0]
    plain = [r for r in coarse if settings[r["case"]]["retained_load_fraction"] == 0]
    if any(r["status"] == "stalled" for r in runs if r not in ruled):
        raise SystemExit("the study record holds a stalled run outside the coarse runs with the two rules: the text says where the stalls are")
    after = [abs(x["swing_plate_w"]) for r in runs if r["status"] == "stalled" for x in r["series"] if x["stroke"] > r["last_discharge_stroke"]]
    mac += [f"\\newcommand{{\\demStudyCoarseRulesRuns}}{{{len(ruled)}}}",
            f"\\newcommand{{\\demStudyCoarseRulesStalled}}{{{sum(r['status'] == 'stalled' for r in ruled)}}}",
            f"\\newcommand{{\\demStudyCoarsePlainRuns}}{{{len(plain)}}}",
            f"\\newcommand{{\\demStudyCoarsePlainComplete}}{{{sum(r['status'] == 'complete' for r in plain)}}}",
            *([f"\\newcommand{{\\demHeldPowerMaxW}}{{{math.ceil(1e3 * max(after)) / 1e3:.3f}}}"] if after else [])]

    # --- the spread over seeds, where the design has more than one seed of a case and a feed ------------------------------
    groups: dict[tuple, list] = {}
    for r in runs:
        groups.setdefault((r["case"], r["feed_class"]), []).append(r)
    for (c, f), rs in groups.items():
        if len(rs) < 2:
            continue
        w = "Study" + STUDY_CASE_WORD.get(c, "Other") + STUDY_FEED_WORD[f] + "Seeds"
        for name, get, nd in (("Q", lambda r: (r["analysis"] or {}).get("throughput_kg_h"), 0),
                              ("P", lambda r: None if (r["analysis"] or {}).get("mean_swing_plate_power_w") is None else r["analysis"]["mean_swing_plate_power_w"] / 1e3, 3)):
            xs = [get(r) for r in rs]
            if any(x is None for x in xs):
                continue
            mean = sum(xs) / len(xs)
            sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (len(xs) - 1))
            mac += [f"\\newcommand{{\\dem{w}{name}Mean}}{{{mean:.{nd}f}}}", f"\\newcommand{{\\dem{w}{name}Sd}}{{{sd:.{nd}f}}}",
                    f"\\newcommand{{\\dem{w}{name}Min}}{{{min(xs):.{nd}f}}}", f"\\newcommand{{\\dem{w}{name}Max}}{{{max(xs):.{nd}f}}}",
                    f"\\newcommand{{\\dem{w}{name}CvPct}}{{{100 * sd / mean:.1f}}}"]
        mac.append(f"\\newcommand{{\\dem{w}N}}{{{len(rs)}}}")
        mac.append(f"\\newcommand{{\\dem{w}Complete}}{{{sum(r['status'] == 'complete' for r in rs)}}}")
    mac += [f"\\newcommand{{\\demStudyRuns}}{{{len(runs)}}}", f"\\newcommand{{\\demStudyMissing}}{{{len(rec['missing'])}}}",
            f"\\newcommand{{\\demStudyPackageVersion}}{{{'.'.join(str(int(x)) for x in rec['crushdem_version'].split('.'))}}}",
            f"\\newcommand{{\\demStudyCommit}}{{{(rec['commit'] or 'unknown')[:7]}}}",
            f"\\newcommand{{\\demStudyBandQ}}{{{100 * rec['bands']['throughput_relative']:g}}}",
            f"\\newcommand{{\\demStudyBandP}}{{{100 * rec['bands']['net_power_relative']:g}}}"]
    feed_rec = _feed_study()
    mac += _dem_against_study(feed_rec["runs"] if feed_rec else [])
    write("numbers-dem-study", "\n".join(mac))


def _dem_against_study(runs: list[dict]) -> list[str]:
    """The product's nine runs set against the runs of the package's study with the same settings, feed class and seed: two
    executions of one deterministic model through two commands (the product's stage, with the frames recorder on for its own
    case, and the package's study command). How many pairs there are, in how many the state, the strokes and the last discharge
    (the document's series read with the package's stall rule against the record's own number) are the same, and
    the largest relative difference of a window throughput, a window net power or a mass passed (the document keeps six
    significant digits, so a difference of a few parts in a million is its rounding)."""
    if not DEM_DOC.is_file():
        return []
    d = _dem()
    blocks = {"single_particle": "simulation", "open_side_from_product": "second_case", "fed_at_measured_rate": "third_case"}
    compared, same, worst = 0, 0, 0.0
    exact: list[str] = []
    for p in d["points"]:
        for case_name, block in blocks.items():
            r = next((x for x in runs if x["case"] == case_name and x["feed_class"] == p["feed_class"] and x["seed"] == d["seed"]), None)
            if r is None:
                continue
            s, a = p[block], r["analysis"] or {}
            compared += 1
            same += int(s["status"] == r["status"] and s["strokes"] == r["strokes"]
                        and _last_discharge(s["series"], d["settings"]["batch_kg"]) == r["last_discharge_stroke"])
            pairs = ((s["throughput_kg_h"], a.get("throughput_kg_h")), (s["mass_passed_kg"], a.get("mass_passed_kg")),
                     (s["net_power_kw"], None if a.get("mean_swing_plate_power_w") is None else a["mean_swing_plate_power_w"] / 1e3))
            for mine, theirs in pairs:
                if mine is not None and theirs:
                    worst = max(worst, abs(mine / theirs - 1.0))
            if case_name == "single_particle" and p["feed_class"] == "63/52" and a.get("throughput_kg_h") and a.get("mean_swing_plate_power_w"):
                # the coarse run of the product's case at full precision from both commands: the document keeps six significant digits
                exact += [f"\\newcommand{{\\demCrossCoarseQdoc}}{{{s['throughput_kg_h']:.6g}}}", f"\\newcommand{{\\demCrossCoarseQrec}}{{{a['throughput_kg_h']:.10g}}}",
                          f"\\newcommand{{\\demCrossCoarsePdoc}}{{{1e3 * s['net_power_kw']:.6g}}}",
                          f"\\newcommand{{\\demCrossCoarsePrec}}{{{a['mean_swing_plate_power_w']:.10g}}}"]
    return [f"\\newcommand{{\\demCrossRuns}}{{{compared}}}", f"\\newcommand{{\\demCrossSame}}{{{same}}}",
            f"\\newcommand{{\\demCrossWorst}}{{{_sci_math_up(worst) if worst > 0 else '0'}}}", *exact]


def _paper(p: dict, key: str) -> float | None:
    """The source paper's own simulated value at a point (contract dem-run 1.1.0), or None where the paper states none."""
    ps = p.get("paper_simulation")
    return None if not ps or ps.get(key) is None else ps[key]["value"]


def _sci(x: float) -> str:
    mant, _, exp = f"{x:.1e}".partition("e")
    return f"${float(mant):g}\\times10^{{{int(exp)}}}$"


def _pm(v: object, se: object, nd: int) -> str:
    return DASH if v is None else f"{num(v, nd)} $\\pm$ {num(se, nd)}"


def _rng(v: object, rng: list, nd: int) -> str:
    return f"{num(v, nd)} [{num(rng[0], nd)}, {num(rng[1], nd)}]"


FEED_STUDY_RECORD = DATA / "crushdem-jaw-study-feed.json"
FEED_CASE_WORD = {"fed_at_once": "Once", "single_particle": "Full", "two_thirds_full": "TwoThirds", "contact": "Contact",
                  "open_side_from_product": "Open", "fed_at_measured_rate": "Rate", "nip_15": "NipLow", "nip_25": "NipHigh"}
FEED_CASE_ORDER = list(FEED_CASE_WORD)
FEED_SEED_WORD = {1: "", 2: "SeedTwo", 3: "SeedThree", 4: "SeedFour", 5: "SeedFive"}


def _feed_study() -> dict | None:
    """The copy of the study record of the feed (crushdem 0.8.0), or None when it is not beside the report."""
    if not FEED_STUDY_RECORD.is_file():
        print(f"{FEED_STUDY_RECORD.name} is not beside the report: the tables of the study of the feed are not regenerated")
        return None
    return _json(FEED_STUDY_RECORD)


def _fed_text(st: dict) -> str:
    """How a case of the study feeds its batch, from its settings in the record."""
    if st["feed"] != "by_level":
        return "at once"
    rate = st.get("feed_rate")
    return f"level {st['feed_level']:g}" + ("" if rate is None else (", measured rate" if rate == "measured" else f", {rate:g} kg/s"))


def tab_dem_feed_study() -> None:
    """The runs of the study of the feed, run by run (how each was fed, how it ended, the services its level held, the window
    values with their errors against the measurement, the energy per kilogram and the product), with the macros the text reads:
    ``\\demFeed<Case><Feed><Seed><Name>``, the rule's count of completed coarse seeds per level, and the quantities of the three
    predictions written with the rule (no sphere held at or above the pivot when the feed keeps a level; the change of the
    throughput of the middle and the fine feed between the feed at once and the feed by level against the spread over the coarse
    seeds; the third case keeping up with its rate and its energy per kilogram against the measured one)."""
    rec = _feed_study()
    if rec is None:
        return
    settings, runs = rec["settings"], rec["runs"]
    runs = sorted(runs, key=lambda r: (FEED_CASE_ORDER.index(r["case"]) if r["case"] in FEED_CASE_ORDER else 99,
                                       list(STUDY_FEED_WORD).index(r["feed_class"]), r["seed"]))
    rows, mac = [], []
    for r in runs:
        a, v, pr = r["analysis"] or {}, r["verdict"], r["product"] or {}
        q, p_w, se_w, e = a.get("throughput_kg_h"), a.get("mean_swing_plate_power_w"), a.get("swing_plate_power_standard_error_w"), a.get("specific_energy_window_j_kg")
        waits = r["flow"].get("n_level_waits")
        dag = "" if r["status"] == "complete" else r"$^{\dagger}$"
        word = lambda name: STUDY_VERDICT.get(v[name]["verdict"], tex(v[name]["verdict"]))  # noqa: E731
        rows.append([r"\texttt{" + breakable(tex(r["case"])) + "}", tex(_fed_text(settings[r["case"]])), tex(r["feed_class"]), str(r["seed"]),
                     tex(STATUS_WORD.get(r["status"], r["status"].replace("_", " "))) + f" ({r['strokes']})" + dag,
                     DASH if waits is None else str(waits),
                     _v(q, 0), _pct(v["throughput"].get("relative_error")), word("throughput"),
                     DASH if p_w is None else (f"{num(p_w / 1e3, 3)}" + ("" if se_w is None else f" $\\pm$ {num(se_w / 1e3, 3)}")),
                     _pct(v["net_power"].get("relative_error")), word("net_power"), _v(e, 0), _v(pr.get("d80_mm"), 1)])
        w = "Feed" + FEED_CASE_WORD.get(r["case"], "Other") + STUDY_FEED_WORD[r["feed_class"]] + FEED_SEED_WORD.get(r["seed"], f"Seed{r['seed']}")
        vals = {"Q": (q, 0), "P": (None if p_w is None else p_w / 1e3, 3), "E": (e, 0), "Dp": (pr.get("d80_mm"), 1),
                "Qerr": (None if v["throughput"].get("relative_error") is None else 100 * v["throughput"]["relative_error"], 0),
                "Perr": (None if v["net_power"].get("relative_error") is None else 100 * v["net_power"]["relative_error"], 0),
                "Eerr": (None if v["specific_energy"].get("relative_error_window") is None else 100 * v["specific_energy"]["relative_error_window"], 0),
                "Strokes": (r["strokes"], 0), "Waits": (waits, 0), "HoldKg": (r["flow"].get("hold_up_kg"), 2),
                "PendingKg": (r["flow"].get("pending_kg"), 2)}
        # the net power's error carries its sign (the prose lists it for three feeds with no typed sign; the other errors take one)
        mac += [f"\\newcommand{{\\dem{w}{k}}}{{{val:{'+' if k == 'Perr' else ''}.{nd}f}}}" for k, (val, nd) in vals.items() if val is not None]
        mac.append(f"\\newcommand{{\\dem{w}Status}}{{{STATUS_WORD.get(r['status'], r['status'].replace('_', ' '))}}}")
    write("tab-dem-feed-study", tabular("@{}L{0.14\\textwidth} L{0.09\\textwidth} l r l r r r l r r l r r@{}",
                                        ["Settings", "Fed", "Feed", "Seed", "End (strokes)", "Waits", "$Q$ (kg/h)", "err (\\%)", "", r"$\bar P$ (kW)",
                                         "err (\\%)", "", "$E$ (J/kg)", "$P_{80}$"], rows))

    def pick(case_name: str, feed: str, seed: int = 1) -> dict | None:
        return next((r for r in runs if (r["case"], r["feed_class"], r["seed"]) == (case_name, feed, seed)), None)

    def q_of(r: dict | None) -> float | None:
        return None if r is None else (r["analysis"] or {}).get("throughput_kg_h")

    # the rule: the completed coarse seeds at each level
    for case_name in ("single_particle", "two_thirds_full", "fed_at_once"):
        coarse = [r for r in runs if r["case"] == case_name and r["feed_class"] == "63/52"]
        w = FEED_CASE_WORD[case_name]
        mac += [f"\\newcommand{{\\demFeed{w}CoarseRuns}}{{{len(coarse)}}}",
                f"\\newcommand{{\\demFeed{w}CoarseComplete}}{{{sum(r['status'] == 'complete' for r in coarse)}}}"]
        qs = [q_of(r) for r in coarse if q_of(r) is not None]
        if len(qs) >= 2:
            mean = sum(qs) / len(qs)
            mac += [f"\\newcommand{{\\demFeed{w}CoarseQmin}}{{{min(qs):.0f}}}", f"\\newcommand{{\\demFeed{w}CoarseQmax}}{{{max(qs):.0f}}}",
                    f"\\newcommand{{\\demFeed{w}CoarseQspreadPct}}{{{100 * (max(qs) - min(qs)) / mean:.1f}}}",
                    f"\\newcommand{{\\demFeed{w}CoarseQspreadKgH}}{{{max(qs) - min(qs):.0f}}}"]
            whole = [r["analysis"]["throughput_whole_run_kg_h"] for r in coarse if q_of(r) is not None]   # what the held-out condition reads
            mac.append(f"\\newcommand{{\\demFeed{w}CoarseQwholeSpreadPct}}"
                       f"{{{100 * (max(whole) - min(whole)) / (sum(whole) / len(whole)):.1f}}}")
        done = [r for r in coarse if r["status"] == "complete"]
        qd = [q_of(r) for r in done if q_of(r) is not None]
        if qd:   # the coarse seeds that completed (the runs fed at once that stall carry a window of the strokes before their stop)
            mac += [f"\\newcommand{{\\demFeed{w}CoarseDoneQmin}}{{{min(qd):.0f}}}", f"\\newcommand{{\\demFeed{w}CoarseDoneQmax}}{{{max(qd):.0f}}}",
                    f"\\newcommand{{\\demFeed{w}CoarseStrokesMin}}{{{min(r['strokes'] for r in done)}}}",
                    f"\\newcommand{{\\demFeed{w}CoarseStrokesMax}}{{{max(r['strokes'] for r in done)}}}"]
        mac.append(f"\\newcommand{{\\demFeed{w}CoarseStalled}}{{{sum(r['status'] == 'stalled' for r in coarse)}}}")
    mac.append(f"\\newcommand{{\\demFeedCaseLevel}}{{{settings['single_particle']['feed_level']:g}}}")
    mac.append(f"\\newcommand{{\\demFeedTwoThirdsLevel}}{{{settings['two_thirds_full']['feed_level']:g}}}")
    # prediction (a): no sphere held at or above the pivot when the feed keeps a level
    by_level = [r for r in runs if settings[r["case"]]["feed"] == "by_level"]
    held_level = [h for h in rec.get("held", []) if settings[h["case"]]["feed"] == "by_level"]
    above = sum(s["above_pivot_mm"] >= 0 for h in held_level for s in h["spheres"])
    mac += [f"\\newcommand{{\\demFeedByLevelRuns}}{{{len(by_level)}}}",
            f"\\newcommand{{\\demFeedByLevelComplete}}{{{sum(r['status'] == 'complete' for r in by_level)}}}",
            f"\\newcommand{{\\demFeedByLevelHeldRuns}}{{{len(held_level)}}}", f"\\newcommand{{\\demFeedByLevelHeldAbovePivot}}{{{above}}}",
            f"\\newcommand{{\\demFeedRuns}}{{{len(runs)}}}", f"\\newcommand{{\\demFeedComplete}}{{{sum(r['status'] == 'complete' for r in runs)}}}",
            f"\\newcommand{{\\demFeedStalled}}{{{sum(r['status'] == 'stalled' for r in runs)}}}"]
    # the run fed by level that does not complete: the sphere it still holds, measured as the study of crushdem 0.7.0 measured its held spheres
    for h in held_level:
        w = "Feed" + FEED_CASE_WORD[h["case"]] + STUDY_FEED_WORD[h["feed_class"]] + FEED_SEED_WORD.get(h["seed"], f"Seed{h['seed']}")
        run = next(r for r in runs if (r["case"], r["feed_class"], r["seed"]) == (h["case"], h["feed_class"], h["seed"]))
        big = max(h["spheres"], key=lambda s: s["diameter_mm"])
        mac += [f"\\newcommand{{\\dem{w}HeldN}}{{{h['n_held']}}}",
                f"\\newcommand{{\\dem{w}HeldDiameter}}{{{big['diameter_mm']:.1f}}}",
                f"\\newcommand{{\\dem{w}HeldBelowPivotMm}}{{{-big['above_pivot_mm']:.0f}}}",
                f"\\newcommand{{\\dem{w}HeldMovedMm}}{{{h['moved_mm']:.2f}}}",
                f"\\newcommand{{\\dem{w}HeldRecordedStrokes}}{{{h['stroke'] - h['first_stroke']}}}",
                f"\\newcommand{{\\dem{w}HeldTouches}}{{{sum(len(s['touches']) for s in h['spheres'])}}}",
                f"\\newcommand{{\\dem{w}HeldInChamber}}{{{sum(s['region'] == 'chamber' for s in h['spheres'])}}}",
                f"\\newcommand{{\\dem{w}HeldLastDischarge}}{{{h['last_discharge_stroke']}}}",
                f"\\newcommand{{\\dem{w}HeldPassedKg}}{{{h['passed_kg']:.3f}}}",
                f"\\newcommand{{\\dem{w}HeldPendingKg}}{{{h['pending_kg']:.3f}}}",
                f"\\newcommand{{\\dem{w}HeldBatchInKg}}{{{run['flow']['mass_in_kg']:.3f}}}"]
    # the runs fed at once that stall: the spheres they hold, by where they stand against the pivot
    for h in (x for x in rec.get("held", []) if settings[x["case"]]["feed"] != "by_level"):
        w = "Feed" + FEED_CASE_WORD[h["case"]] + STUDY_FEED_WORD[h["feed_class"]] + FEED_SEED_WORD.get(h["seed"], f"Seed{h['seed']}")
        mac += [f"\\newcommand{{\\dem{w}HeldN}}{{{h['n_held']}}}",
                f"\\newcommand{{\\dem{w}HeldInChamber}}{{{sum(s['region'] == 'chamber' for s in h['spheres'])}}}"]
    # prediction (b): the middle and the fine feed, at once against by level, in percent of the feed at once and in kg/h
    for feed, word in (("31.5/26.5", "Mid"), ("16/13.2", "Fine")):
        a, b = q_of(pick("fed_at_once", feed)), q_of(pick("single_particle", feed))
        if a is not None and b is not None:
            mac += [f"\\newcommand{{\\demFeedOnceFull{word}QchangePct}}{{{100 * (b - a) / a:+.1f}}}",
                    f"\\newcommand{{\\demFeedOnceFull{word}QchangeKgH}}{{{abs(b - a):.0f}}}"]
    # prediction (c): the third case against its rate, and its energy per kilogram against the measured one
    for feed, word in STUDY_FEED_WORD.items():
        r = pick("fed_at_measured_rate", feed)
        rate = None if r is None or r["feed"].get("rate_kg_s") is None else 3600.0 * r["feed"]["rate_kg_s"]
        q = q_of(r)
        if rate is not None:
            mac.append(f"\\newcommand{{\\demFeedRate{word}RateKgH}}{{{rate:.0f}}}")
            if q is not None:
                mac.append(f"\\newcommand{{\\demFeedRate{word}QoverRate}}{{{q / rate:.3f}}}")
                mac.append(f"\\newcommand{{\\demFeedRate{word}BehindPct}}{{{100 * (1 - q / rate):.1f}}}")
        e = None if r is None else (r["analysis"] or {}).get("specific_energy_window_j_kg")
        me = None if r is None else r["verdict"]["specific_energy"].get("measured_j_kg")
        if e is not None and me:
            mac.append(f"\\newcommand{{\\demFeedRate{word}EoverMeasured}}{{{e / me:.2f}}}")
    # the runs fed at once that the study of crushdem 0.7.0 also ran (the same feed class and seed, the case of that release under
    # the name fed_at_once): how many there are and in how many the state, the strokes and the window throughput are the same
    old_rec = _study()
    if old_rec is not None:
        before = {(r["feed_class"], r["seed"]): r for r in old_rec["runs"] if r["case"] == "single_particle"}
        shared = [(before[(r["feed_class"], r["seed"])], r) for r in runs if r["case"] == "fed_at_once" and (r["feed_class"], r["seed"]) in before]
        same = sum(o["status"] == n["status"] and o["strokes"] == n["strokes"] and q_of(o) == q_of(n) for o, n in shared)
        mac += [f"\\newcommand{{\\demFeedOnceSharedRuns}}{{{len(shared)}}}", f"\\newcommand{{\\demFeedOnceSharedSame}}{{{same}}}"]
        # what the feed by level changes besides the stall: every settings, feed class and seed that both records ran and completed,
        # fed at once in 0.7.0 and by level in 0.8.0; the largest change of the window power and energy, the verdicts that change
        pairs = []
        for o in old_rec["runs"]:
            n = pick(o["case"], o["feed_class"], o.get("seed", 1))
            if n is not None and settings.get(n["case"], {}).get("feed") == "by_level" and o["status"] == n["status"] == "complete":
                pairs.append((o, n))
        rel = lambda o, n, k: 100 * (n["analysis"][k] / o["analysis"][k] - 1)  # noqa: E731
        moves = [abs(rel(o, n, k)) for o, n in pairs for k in ("mean_swing_plate_power_w", "specific_energy_window_j_kg")]
        flips = [(o, n, k) for o, n in pairs for k in n["verdict"] if k in o["verdict"] and o["verdict"][k]["verdict"] != n["verdict"][k]["verdict"]]
        mac += [f"\\newcommand{{\\demFeedChangeRuns}}{{{len(pairs)}}}", f"\\newcommand{{\\demFeedChangeMaxPct}}{{{max(moves):.0f}}}",
                f"\\newcommand{{\\demFeedChangeFlips}}{{{len(flips)}}}"]
        if len(flips) == 1:   # the one verdict that changes, named in the prose of the results; a second one fails the build here
            o, n, k = flips[0]
            assert (o["case"], o["feed_class"], k) == ("open_side_from_product", "16/13.2", "net_power"), flips[0][:1]
            mac += [f"\\newcommand{{\\demFeedFlipFrom}}{{{o['verdict'][k]['verdict']}}}", f"\\newcommand{{\\demFeedFlipTo}}{{{n['verdict'][k]['verdict']}}}"]
        else:
            assert not flips, [(o["case"], o["feed_class"], k) for o, n, k in flips]
        mid = next(((o, n) for o, n in pairs if (o["case"], o["feed_class"]) == ("single_particle", "31.5/26.5")), None)
        if mid is not None:
            o, n = mid
            mac += [f"\\newcommand{{\\demFeedMidPonceW}}{{{o['analysis']['mean_swing_plate_power_w']:.0f}}}",
                    f"\\newcommand{{\\demFeedMidPlevelW}}{{{n['analysis']['mean_swing_plate_power_w']:.0f}}}",
                    f"\\newcommand{{\\demFeedMidEonceJkg}}{{{o['analysis']['specific_energy_window_j_kg']:.0f}}}",
                    f"\\newcommand{{\\demFeedMidElevelJkg}}{{{n['analysis']['specific_energy_window_j_kg']:.0f}}}"]
    # the share of the fall of power and energy from the runs with the tabulated contact (fed at once) to the product's case (fed by
    # level) that the change of feed alone accounts for, at the two feeds both have: (fed at once - by level) / (tabulated - by level)
    tab = _json(ROOT / TABULATED_COPY) if (ROOT / TABULATED_COPY).is_file() else None
    for feed, word in (("63/52", "Coarse"), ("16/13.2", "Fine")):
        tp = None if tab is None else next((p["simulation"] for p in tab["points"] if p["feed_class"] == feed), None)
        o, n = pick("fed_at_once", feed), pick("single_particle", feed)
        if tp is None or o is None or n is None or tp.get("net_power_kw") is None:
            continue
        p_once, p_level = o["analysis"]["mean_swing_plate_power_w"] / 1000.0, n["analysis"]["mean_swing_plate_power_w"] / 1000.0
        e_once, e_level = o["analysis"]["specific_energy_window_j_kg"], n["analysis"]["specific_energy_window_j_kg"]
        mac += [f"\\newcommand{{\\demFeedShare{word}PPct}}{{{100 * (p_once - p_level) / (tp['net_power_kw'] - p_level):.0f}}}",
                f"\\newcommand{{\\demFeedShare{word}EPct}}{{{100 * (e_once - e_level) / (tp['specific_energy_j_kg'] - e_level):.0f}}}"]
    # the spread of the window power and energy over the coarse seeds of the case fed by level (the scale of the changes above)
    full = [r for r in runs if r["case"] == "single_particle" and r["feed_class"] == "63/52" and r["status"] == "complete"]
    ps = [r["analysis"]["mean_swing_plate_power_w"] for r in full]
    es = [r["analysis"]["specific_energy_window_j_kg"] for r in full]
    if len(full) >= 2:
        mac += [f"\\newcommand{{\\demFeedFullCoarsePspreadW}}{{{max(ps) - min(ps):.0f}}}", f"\\newcommand{{\\demFeedFullCoarseEspreadJkg}}{{{max(es) - min(es):.0f}}}"]
    # prediction (b), the reading of its spread: over the coarse seeds fed at once that complete (named in the text as the other reading)
    once_done = [q_of(r) for r in runs if r["case"] == "fed_at_once" and r["feed_class"] == "63/52" and r["status"] == "complete"]
    if len(once_done) >= 2:
        mac.append(f"\\newcommand{{\\demFeedOnceCoarseDoneQspreadKgH}}{{{max(once_done) - min(once_done):.1f}}}")
    # prediction (c), keeping up as the hold-up that stays bounded: the largest hold-up of the third case and of the case fed by level
    # at each feed (the services at which the level held the feed back are the Waits macros of the runs above)
    for feed, word in STUDY_FEED_WORD.items():
        for case_name, w in (("fed_at_measured_rate", "Rate"), ("single_particle", "Full")):
            r = pick(case_name, feed)
            if r is not None and r.get("series"):
                mac.append(f"\\newcommand{{\\demFeed{w}{word}HoldMaxKg}}{{{max(s['hold_up_kg'] for s in r['series']):.2f}}}")
    write("numbers-dem-feed-study", "\n".join(mac))


if __name__ == "__main__":
    parity_numbers()
    tab_surveys()
    tab_cases()
    tab_machines()
    tab_power_parity()
    tab_bench()
    tab_lpd()
    tab_leaky()
    tab_uncertainty()
    tab_pairs()
    tab_comparison()
    numbers_drift()
    numbers_fits()
    numbers_ranking()
    tab_resources()
    tab_band()
    tab_morrell()
    tab_priors()
    tab_contraction()
    tab_convergence()
    tab_adoption()
    tab_surrogate()
    tab_anomaly()
    tab_contracts()
    schemas()
    tab_sastri_table2()
    tab_dem_parameters()
    tab_lab_measured()
    tab_dem_results()
    tab_dem_study()
    tab_dem_feed_study()
    numbers_dem_tabulated()
    numbers_dem_validation()
    hashes()
    print("tables written to", OUT)
