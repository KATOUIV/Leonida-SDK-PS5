"""Static, multi-file porting plan for legacy Lua and Luau sources."""

import authoring
import native_guides
from native_scan import MAX_CALLS

MAX_FILES = 32


def _scan(paths, data, reference, profile, framework):
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError(f"expected 1 to {MAX_FILES} legacy source files")
    entries = native_guides.read_guides(data)
    extra = native_guides.read_guides(data, framework=True) if framework else None
    files, groups, identities = [], {}, set()
    symbols = patterns = notes = 0
    for number, path in enumerate(paths, 1):
        try:
            stat = path.stat()
            identity = stat.st_dev, stat.st_ino
            if identity in identities:
                raise ValueError("duplicate source")
            identities.add(identity)
            scan = native_guides.report(entries, reference, profile, path=path, framework=extra)
        except (OSError, UnicodeError, RuntimeError):
            raise ValueError(f"input {number} is unreadable or is not UTF-8") from None
        except ValueError as exc:
            # Only emit scanner diagnostics. Paths, source and unknown names stay local.
            raise ValueError(f"input {number}: {exc}") from None
        symbols += scan["candidates"]
        patterns += scan.get("frameworkCandidates", 0)
        notes += len(scan.get("frameworkReview", []))
        if max(symbols, patterns, notes) > MAX_CALLS:
            raise ValueError(f"too many calls across files, limit {MAX_CALLS} per pass")
        files.append(dict(index=number, candidates=scan["candidates"],
                          frameworkCandidates=scan.get("frameworkCandidates", 0),
                          unknownLines=scan["unknownLines"],
                          frameworkReview=scan.get("frameworkReview", []),
                          namespaceMismatchLines=scan["namespaceMismatchLines"],
                          frameworkUnknownLines=scan.get("frameworkUnknownLines", [])))
        for match in scan["matches"]:
            lines = match.pop("lines")
            key = match["name"], match.get("variant", "")
            row = groups.setdefault(key, dict(match, sites=[], occurrences=0))
            row["sites"].append(dict(file=number, lines=lines))
            row["occurrences"] += len(lines)
    return files, [groups[key] for key in sorted(groups)], symbols + patterns


def plan(paths, data, reference, profile, profiles, *, framework=None, declared=None):
    """Count complete suggested workflows. Never infer compatibility from a match."""
    files, workflows, candidates = _scan(paths, data, reference, profile, framework)
    targets = {p["name"]: set(p["operations"]) for p in profiles}
    coverage = {key: dict(workflows=0, occurrences=0) for key in targets}
    selected, permissions, gaps = set(), set(), set()
    count = matched = eligible = 0
    for row in workflows:
        matched += row["occurrences"]
        keys = {*row["needs"], row["operation"]}
        row["firstProfile"] = None
        for key, available in targets.items():
            if keys <= available:
                if row["firstProfile"] is None:
                    row["firstProfile"] = key
                coverage[key]["workflows"] += 1
                coverage[key]["occurrences"] += row["occurrences"]
        if row["missing"]:
            row["review"] = "missing-operations"
            continue
        required = set(row["permissions"])
        missing = sorted(required - set(declared)) if declared is not None else []
        if missing:
            row.update(review="missing-permissions", undeclared=missing)
            gaps.update(missing)
            continue
        row["review"] = "review-semantics"
        selected.update(keys)
        permissions.update(required)
        count += 1
        eligible += row["occurrences"]

    return dict(
        format="leonida-port-v1", sdk=reference["profile"]["version"],
        evidence="static-only", liveVerified=False, profile=profile["name"],
        framework=framework, declared=declared,
        guidance=[
            "Rewrite manually. Compare intent, arguments, ownership, units and callback timing.",
            "Profile counts cover complete suggested steps only, before package permissions.",
            "A candidate is a lexical match. Neither matches nor empty results certify compatibility.",
            "Review unknown sites and permission gaps separately. Never expand permissions automatically.",
        ],
        counts=dict(candidates=candidates, unrecognized=candidates-matched,
                    manualSites=sum(len(f["frameworkReview"]) for f in files),
                    workflows=len(workflows), recognizedOccurrences=matched,
                    selectedWorkflows=count, selectedOccurrences=eligible),
        files=files, workflows=workflows, profileCoverage=coverage,
        reviewGuidance=native_guides.review_notes(n for f in files for n in f["frameworkReview"]),
        firstProfileCoveringGuides=next((key for key, values in coverage.items()
                                       if workflows and values["workflows"] == len(workflows)), None),
        selectedOperations=sorted(selected), selectedPermissions=sorted(permissions),
        undeclared=sorted(gaps),
    )


def add_context(result, reference, profile, explain):
    # An empty operation filter normally requests the full SDK. Here it means no hits.
    requested = result["selectedOperations"]
    result["context"] = None
    if requested:
        selected = authoring.select(reference, profile, result["declared"], requested, explain)
        result["context"] = authoring.context(selected, profile, requested)
