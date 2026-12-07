#!/usr/bin/env python3
"""
Summarize the HDR metadata tests (enctests/test_configs/hdr_metadata_tests.yml) as markdown tables for
tests/hdr-metadata-tests/hdr-metadata-tests.md.

Run the tests once per FFmpeg version first (from enctests/), e.g.:

    rez-env encodingguidelines_env ffmpeg-9.0.2 -- \
        python -m testframework.main --test-config test_configs/hdr_metadata_tests.yml --source-folder ./sources --force

then, from the repository root:

    python3 tests/hdr_metadata_summary.py --versions 8.1 9.0.2 9.1

It reads enctests/results/ffmpeg_version_<v>/<platform>/hdr_metadata_tests-encode/hdr_metadata_tests.otio and the
expected values (the assertresults blocks) from the config, and writes tests/hdr-metadata-tests/summary.md.
"""
import argparse
import glob
import json
import os
import re
from datetime import date

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "enctests", "test_configs", "hdr_metadata_tests.yml")
RESULTS = os.path.join(ROOT, "enctests", "results")
OUTPUT = os.path.join(ROOT, "tests", "hdr-metadata-tests", "summary.md")

CONTAINERS = {".mp4": "MP4", ".mov": "MOV", ".mkv": "MKV", ".webm": "WebM", ".mxf": "MXF"}
FIELDS = ("mastering_display", "content_light", "bitstream_mastering_display", "bitstream_content_light")
ABSENT = ("none", "not written")

# Worst first: the status a pair of tests (md1000 and md4000) gets is the worst of the two.
STATUS_ORDER = ["fail", "unexpected", "known", "pass", "skipped", "missing"]
STATUS_TEXT = {
    "fail": "❌ fail",
    "unexpected": "❗ unexpected pass",
    "known": "⚠️ known issue",
    "pass": "✅",
    "skipped": "skipped",
    "missing": "not run",
}


def load_results(results_dir, version):
    """{(test name, wedge name): aswf_enctests metadata} for one FFmpeg version."""
    pattern = os.path.join(results_dir, f"ffmpeg_version_{version}", "*", "hdr_metadata_tests-encode",
                           "hdr_metadata_tests.otio")
    found = {}
    for path in glob.glob(pattern):
        with open(path) as f:
            data = json.load(f)

        def walk(node):
            if isinstance(node, dict):
                meta = node.get("metadata")
                info = meta.get("aswf_enctests") if isinstance(meta, dict) else None
                if isinstance(info, dict) and "wedge_name" in info and "results" in info:
                    found[(info["test_prefix"], info["wedge_name"])] = info
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(data)
    return found


def load_config(path):
    """{test name: (suffix, {wedge: encode args}, {field: expected string})}."""
    with open(path) as f:
        config = yaml.safe_load(f)
    tests = {}
    for key, test in config.items():
        if not key.startswith("test_"):
            continue
        expected = {}
        for comparison in test.get("comparisontest", []):
            if comparison.get("testtype") == "assertresults":
                for check in comparison.get("tests", []):
                    if check.get("assert") == "stringmatch":
                        expected[check["value"]] = check["string"]
        tests[test["name"]] = (test.get("suffix", ""), test.get("wedges", {}), expected)
    return tests


def status(info):
    if info is None:
        return "missing"
    result = info["results"]
    if result.get("skipped"):
        return "skipped"
    if result.get("unexpected_pass"):
        return "unexpected"
    if result.get("known_issue"):
        return "known"
    return "pass" if result.get("success") else "fail"


def worst(statuses):
    return min(statuses, key=STATUS_ORDER.index)


def peak(value):
    """The mastering display peak in cd/m2, from x265's master-display units."""
    match = re.search(r"L\((\d+),", value or "")
    return f"{int(match.group(1)) / 10000:g}" if match else None


def field_state(infos, expected, field):
    """'yes', 'no', 'wrong' or None (not checked), over the runs of a test pair."""
    if field not in expected:
        return None
    states = set()
    for info, want in zip(infos, expected[field]):
        value = info["results"].get(field)
        if value is None:
            return None
        states.add("yes" if value == want else "no" if value in ABSENT else "wrong")
    return "wrong" if "wrong" in states else "no" if "no" in states else "yes"


def describe(md, cll):
    """One cell for the mastering display and content light level states."""
    if md is None and cll is None:
        return "not checked"
    if md == cll:
        return {"yes": "yes", "no": "**no**", "wrong": "**wrong values**"}[md]
    if md == "yes" and cll == "no":
        return "mastering display only, **no content light level**"
    if md == "no" and cll == "yes":
        return "content light level only, **no mastering display**"
    return f"mastering display {md or 'not checked'}, content light level {cll or 'not checked'}"


def encoder_label(wedge_name, args):
    encoder = args.get("-c:v")
    if encoder is None:
        return "HTJ2K (`ojph_compress`, `-c:v copy`)" if "htj2k" in wedge_name else f"`{wedge_name}`"
    if encoder == "dnxhd":
        return "`dnxhd` (DNxHR)"
    return f"`{encoder}`"


def pair_rows(config, results, versions, tests):
    """Rows for tests that come as _md1000/_md4000 pairs; tests is a list of md1000 test names."""
    rows = []
    for name in tests:
        partner = name.replace("_md1000", "_md4000")
        suffix, wedges, expected = config[name]
        _, _, expected4000 = config.get(partner, (None, None, {}))
        for wedge, args in wedges.items():
            latest = None
            cells = []
            for version in versions:
                infos = [results[version].get((name, wedge)), results[version].get((partner, wedge))]
                cells.append(STATUS_TEXT[worst([status(i) for i in infos])])
                ran = [i for i in infos if status(i) not in ("skipped", "missing")]
                if len(ran) == 2:
                    latest = (infos, version)
            if latest:
                infos = latest[0]
                exp = {f: [expected[f], expected4000.get(f, expected[f])] for f in expected}
                container = describe(field_state(infos, exp, "mastering_display"),
                                     field_state(infos, exp, "content_light"))
                bitstream = describe(field_state(infos, exp, "bitstream_mastering_display"),
                                     field_state(infos, exp, "bitstream_content_light"))
            else:
                container = bitstream = "not run"
            rows.append([encoder_label(wedge, args), CONTAINERS.get(suffix, suffix), container, bitstream] + cells)
    return rows


def single_rows(config, results, versions, name):
    """Rows for a single test (no md4000 partner)."""
    suffix, wedges, expected = config[name]
    rows = []
    for wedge, args in wedges.items():
        latest = None
        cells = []
        for version in versions:
            info = results[version].get((name, wedge))
            cells.append(STATUS_TEXT[status(info)])
            if status(info) not in ("skipped", "missing"):
                latest = info
        if latest:
            exp = {f: [expected[f]] for f in expected}
            container = describe(field_state([latest], exp, "mastering_display"),
                                 field_state([latest], exp, "content_light"))
            bitstream = describe(field_state([latest], exp, "bitstream_mastering_display"),
                                 field_state([latest], exp, "bitstream_content_light"))
        else:
            container = bitstream = "not run"
        rows.append([encoder_label(wedge, args), CONTAINERS.get(suffix, suffix), container, bitstream] + cells)
    return rows


def precedence_rows(config, results, versions, name):
    """Which peak each place holds when -mastering_display (1000) and the encoder flag (4000) disagree."""
    suffix, wedges, _ = config[name]
    rows = []
    for wedge, args in wedges.items():
        latest = None
        cells = []
        for version in versions:
            info = results[version].get((name, wedge))
            cells.append(STATUS_TEXT[status(info)])
            if status(info) not in ("skipped", "missing"):
                latest = info
        if latest:
            r = latest["results"]
            container = f"{peak(r.get('mastering_display')) or r.get('mastering_display')} cd/m², MaxCLL {(r.get('content_light') or '').split(',')[0]}"
            bitstream = f"{peak(r.get('bitstream_mastering_display')) or r.get('bitstream_mastering_display')} cd/m², MaxCLL {(r.get('bitstream_content_light') or '').split(',')[0]}"
        else:
            container = bitstream = "not run"
        rows.append([encoder_label(wedge, args), CONTAINERS.get(suffix, suffix), container, bitstream] + cells)
    return rows


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join([":---"] * len(header)) + " |"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--versions", nargs="+", required=True, help="FFmpeg versions, as in ffmpeg_version_<v>")
    parser.add_argument("--results", default=RESULTS)
    parser.add_argument("--config", default=CONFIG)
    parser.add_argument("-o", "--output", default=OUTPUT)
    args = parser.parse_args()

    config = load_config(args.config)
    results = {v: load_results(args.results, v) for v in args.versions}
    for version, found in results.items():
        if not found:
            print(f"WARNING: no results for FFmpeg {version}")

    version_cols = [f"FFmpeg {v}" for v in args.versions]
    pairs = [n for n in config if n.endswith("_md1000")]
    options = [n for n in pairs if "htj2k" not in n]
    htj2k = [n for n in pairs if "htj2k" in n]

    out = [
        f"<!-- Made by tests/hdr_metadata_summary.py on {date.today().isoformat()} from "
        f"enctests/test_configs/hdr_metadata_tests.yml; do not edit by hand. -->",
        "",
        "### `-mastering_display` and `-content_light`",
        "",
        "Each row is a pair of encodes, one with a 1000 cd/m² mastering display and MaxCLL, one with 4000; \"yes\" means "
        "both kept the exact values. The options need FFmpeg 9.0, so earlier versions skip these tests.",
        "",
        table(["Encoder", "Container", "In the container", "In the bitstream"] + version_cols,
              sorted(pair_rows(config, results, args.versions, options + htj2k),
                     key=lambda row: (row[0].startswith("HTJ2K"), row[0], row[1]))),
        "",
        "\"Not checked\": the bitstream is not read for ProRes, DNxHR, FFV1 and HTJ2K (`trace_headers` cannot read "
        "them), VP9 has no place for the metadata in its bitstream, and the WebM tests check only the container.",
        "",
        "### The encoders' own parameters",
        "",
        "`-x265-params`, `-x264-params` and `-svtav1-params`, with no `-mastering_display` (1000 cd/m²). These work "
        "on every version, but only reach the bitstream.",
        "",
        table(["Encoder", "Container", "In the container", "In the bitstream"] + version_cols,
              single_rows(config, results, args.versions, "test_hdr_meta_own_flags")),
        "",
        "### Both at once, with different values",
        "",
        "`-mastering_display` says 1000 cd/m² and the encoder's own parameter 4000. The test passes when "
        "`-mastering_display` sets the container and the encoder's parameter the bitstream, so the two disagree.",
        "",
        table(["Encoder", "Container", "Container holds", "Bitstream holds"] + version_cols,
              precedence_rows(config, results, args.versions, "test_hdr_meta_precedence")),
    ]
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        f.write("\n".join(out) + "\n")
    print("Written:", args.output)


if __name__ == "__main__":
    main()
