#!/usr/bin/env python3
"""
Static scan of Vue 3 single-file components.

Collects *signals* (not verdicts) about component structure, performance
patterns and cross-file duplication, and prints them as markdown. Everything
here is regex-based, so treat each signal as a lead to verify by reading the
code, not as a confirmed finding.

Usage:
  vue_scan.py [TARGET ...] [--reuse-root DIR] [--router FILE ...]

  TARGET       .vue files or directories to analyze in detail (default: client/src)
  --reuse-root directory scanned for cross-file duplication (default: client/src).
               Kept separate from TARGET so a scan of one changed file can still
               tell you "this helper already exists in 6 other files".
  --router     files to check for eagerly imported route components
               (default: auto-detect main.js / router files under reuse-root)

Standard library only; Python 3.8+.
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

BUILTIN_TAGS = {
    "Teleport", "Transition", "TransitionGroup", "KeepAlive", "Suspense",
    "RouterView", "RouterLink", "Component", "Slot", "Template",
}
LARGE_COMPONENT_LINES = 400
LARGE_SCRIPT_LINES = 250
LARGE_TEMPLATE_LINES = 200
MIN_DUP_FILES = 2      # a helper defined in this many files is a reuse candidate
MIN_CSS_DUP_FILES = 3  # CSS is noisier, so require more copies
MIN_TEMPLATE_CALLS = 5 # below this, template calls are normal and not worth a signal
JS_GLOBALS = {"String", "Number", "Boolean", "Math", "Object", "Array", "JSON",
              "Date", "parseInt", "parseFloat", "isNaN", "encodeURIComponent"}


# ---------------------------------------------------------------- parsing ---

def split_blocks(text):
    """Return {'template': str, 'script': str, 'style': str, 'script_setup': bool}.

    Uses the *outermost* <template> (first open tag, last close tag) because
    nested <template v-if> blocks are common.
    """
    blocks = {"template": "", "script": "", "style": "", "script_setup": False}
    t_open = re.search(r"<template(\s[^>]*)?>", text)
    t_close = text.rfind("</template>")
    if t_open and t_close > t_open.end():
        blocks["template"] = text[t_open.end():t_close]
    scripts = re.findall(r"<script(\s[^>]*)?>(.*?)</script>", text, re.S)
    blocks["script"] = "\n".join(body for _, body in scripts)
    blocks["script_setup"] = any("setup" in (attrs or "") for attrs, _ in scripts)
    blocks["style"] = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
    return blocks


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def pascal(name):
    return "".join(part.capitalize() for part in re.split(r"[-_]", name))


# ------------------------------------------------------- per-file analysis ---

def analyze_file(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    b = split_blocks(text)
    tpl, script, style = b["template"], b["script"], b["style"]
    signals = []  # (category, line, message)

    def add(cat, idx, msg):
        signals.append((cat, line_of(text, idx) if idx is not None else None, msg))

    # API style
    if b["script_setup"]:
        api = "script setup"
    elif re.search(r"\bsetup\s*\(", script):
        api = "setup() (Composition API)"
    elif re.search(r"\b(data|methods)\s*\(?\s*\)?\s*[:{]", script):
        api = "Options API"
    else:
        api = "unknown"

    # --- v-for keys and v-if/v-for on the same element
    for m in re.finditer(r"<([a-zA-Z][\w-]*)([^>]*?\sv-for=\"([^\"]+)\"[^>]*)>", tpl, re.S):
        tag, attrs, expr = m.group(1), m.group(2), m.group(3)
        idx = text.find(m.group(0))
        key = re.search(r":key=\"([^\"]+)\"", attrs)
        index_var = re.match(r"\s*\(\s*\w+\s*,\s*(\w+)\s*\)", expr)
        if not key:
            add("perf", idx, f"`v-for=\"{expr}\"` on <{tag}> has no `:key`")
        elif index_var and key.group(1).strip() == index_var.group(1):
            add("perf", idx, f"`v-for=\"{expr}\"` uses the loop index as `:key` (\"{key.group(1)}\")")
        if re.search(r"\sv-if=", attrs):
            add("perf", idx, f"`v-if` and `v-for` on the same <{tag}>; v-if is evaluated per item (Vue 3: v-if wins and can't see the loop var)")

    # --- function calls in template interpolations / bindings (re-run every render)
    calls = re.findall(r"\{\{\s*([A-Za-z_$][\w$]*)\s*\(", tpl)
    calls += re.findall(r"\s:[\w.-]+=\"\s*([A-Za-z_$][\w$]*)\s*\(", tpl)
    # i18n lookups and JS built-ins are cheap and expected; don't count them
    calls = [c for c in calls if c not in {"t", "$t"} | JS_GLOBALS]
    if len(calls) >= MIN_TEMPLATE_CALLS:
        top = sorted(set(calls), key=calls.count, reverse=True)
        # "info", not "perf": formatting calls are usually cheap. Only worth
        # escalating when a call does real work (filter/sort/reduce) per render
        # or per v-for row. The skill is told to check the function body.
        add("info", None, f"{len(calls)} function calls in template expressions, re-run on every render "
            f"(most frequent: {', '.join(f'{c}×{calls.count(c)}' for c in top[:5])}). "
            "Check the bodies: a call that filters/sorts/reduces data is a computed-property candidate.")

    # --- array transforms inside the template (filter/sort/map per render)
    for m in re.finditer(r"v-for=\"[^\"]*\b(in|of)\s+([^\"]*\.(filter|sort|map|slice|reduce)\([^\"]*)\"", tpl):
        add("perf", text.find(m.group(0)), f"array transform inside v-for source: `{m.group(2).strip()[:70]}`; move to a computed")

    # --- watchers
    for m in re.finditer(r"deep\s*:\s*true", script):
        add("perf", text.find(script) + m.start(), "deep watcher; traverses the whole object on every change")
    n_watch = len(re.findall(r"\bwatch(Effect)?\s*\(", script))

    # --- listeners/timers without cleanup (leaks across route changes)
    for added, removed, label in [
        (r"addEventListener\(", r"removeEventListener\(", "addEventListener without removeEventListener"),
        (r"\bsetInterval\(", r"\bclearInterval\(", "setInterval without clearInterval"),
    ]:
        if re.search(added, script) and not re.search(removed, script):
            add("perf", text.find(script) + re.search(added, script).start(), label)

    # --- console logging left in
    logs = [m.start() for m in re.finditer(r"console\.(log|debug)\(", script)]
    if logs:
        add("perf", text.find(script) + logs[0], f"{len(logs)} console.log/debug calls (runs in production; some may be in hot paths)")

    # --- large reactive data that never changes
    for m in re.finditer(r"\b(ref|reactive)\(\s*\[\s*\{", script):
        add("perf", text.find(script) + m.start(), "ref/reactive initialised with an inline array of objects; if it's static, a plain const (or shallowRef) avoids deep reactivity")

    # --- components used in the template vs. imported/registered
    used = set()
    for m in re.finditer(r"<([A-Z][A-Za-z0-9]+|[a-z]+-[a-z0-9-]+)[\s/>]", tpl):
        name = m.group(1)
        used.add(name if name[0].isupper() else pascal(name))
    used -= BUILTIN_TAGS
    imported = set(re.findall(r"import\s+([A-Z]\w*)\s+from\s+['\"][^'\"]+\.vue['\"]", script))
    for name in sorted(used - imported):
        idx = re.search(rf"<{name}[\s/>]", text) or re.search(rf"<{re.sub(r'(?<!^)([A-Z])', r'-\1', name).lower()}[\s/>]", text)
        add("structure", idx.start() if idx else None, f"<{name}> is used in the template but never imported (renders nothing; Vue warns 'Failed to resolve component')")
    # An import only counts as used if it appears in the template or somewhere
    # in the script other than its import line and a `components: {}` entry
    script_refs = re.sub(r"^\s*import\b.*$", "", script, flags=re.M)
    script_refs = re.sub(r"components\s*:\s*\{[^}]*\}", "", script_refs)
    for name in sorted(imported - used):
        if not re.search(rf"\b{name}\b", script_refs):
            add("structure", None, f"{name} is imported but never used (dead import; it still ships in the bundle)")

    # --- size
    lines = text.count("\n") + 1
    sizes = {k: (v.count("\n") + 1 if v.strip() else 0) for k, v in (("template", tpl), ("script", script), ("style", style))}
    if lines > LARGE_COMPONENT_LINES:
        add("structure", None, f"large component: {lines} lines (template {sizes['template']}, script {sizes['script']}, style {sizes['style']})")
    if sizes["template"] > LARGE_TEMPLATE_LINES:
        add("structure", None, f"template is {sizes['template']} lines; look for self-contained sections to extract as child components")
    if sizes["script"] > LARGE_SCRIPT_LINES:
        add("structure", None, f"script is {sizes['script']} lines; look for logic groups to extract as composables")

    # --- reuse facts for the cross-file pass
    helpers = set(re.findall(r"(?:const|let)\s+([a-z]\w*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>", script))
    helpers |= set(re.findall(r"function\s+([a-z]\w*)\s*\(", script))
    helpers -= {"setup", "data"}
    selectors = set()
    for m in re.finditer(r"(^|})\s*([^{}@/][^{}]*?)\s*\{", style):
        for sel in m.group(2).split(","):
            sel = sel.strip()
            if sel.startswith(".") and " " not in sel and len(sel) > 3:
                selectors.add(sel)
    has_load_state = bool(re.search(r"\bloading\s*=\s*ref\(", script) and re.search(r"\berror\s*=\s*ref\(", script))

    return {
        "path": path, "lines": lines, "sizes": sizes, "api": api, "watchers": n_watch,
        "signals": signals, "helpers": helpers, "selectors": selectors,
        "has_load_state": has_load_state,
    }


# --------------------------------------------------------- cross-file pass ---

def find_router_files(root):
    candidates = list(root.glob("main.js")) + list(root.glob("main.ts")) + list(root.rglob("router*.js")) + list(root.rglob("router/*.js"))
    return [p for p in dict.fromkeys(candidates) if p.is_file()]


def eager_routes(router_files):
    out = []
    for f in router_files:
        text = f.read_text(encoding="utf-8", errors="replace")
        imports = dict(re.findall(r"import\s+(\w+)\s+from\s+['\"]([^'\"]+\.vue)['\"]", text))
        for name in re.findall(r"component\s*:\s*(\w+)", text):
            if name in imports:
                out.append((f, name, imports[name]))
    return out


def rel(p, base):
    try:
        return str(p.relative_to(base))
    except ValueError:
        return str(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*", default=["client/src"])
    ap.add_argument("--reuse-root", default="client/src")
    ap.add_argument("--router", nargs="*")
    args = ap.parse_args()

    cwd = Path.cwd()
    targets = []
    for t in args.targets:
        p = Path(t)
        if p.is_dir():
            targets += sorted(p.rglob("*.vue"))
        elif p.suffix == ".vue" and p.is_file():
            targets.append(p)
        else:
            print(f"warning: skipping {t} (not a .vue file or directory)", file=sys.stderr)
    targets = [p for p in targets if "node_modules" not in p.parts]
    if not targets:
        sys.exit("no .vue files found in the given targets")

    reuse_root = Path(args.reuse_root)
    corpus_paths = sorted(p for p in reuse_root.rglob("*.vue") if "node_modules" not in p.parts) if reuse_root.is_dir() else []
    analyses = {p.resolve(): analyze_file(p) for p in set(targets) | set(corpus_paths)}
    target_set = {p.resolve() for p in targets}

    print(f"# Vue scan: {len(targets)} component(s) analyzed, {len(corpus_paths)} scanned for reuse\n")
    print("Signals are regex-based leads. Verify each against the code before reporting it.\n")

    # Overview table, largest first
    print("## Overview\n")
    print("| Component | Lines | Template | Script | Style | API style | Watchers |")
    print("|---|---|---|---|---|---|---|")
    for a in sorted((analyses[p] for p in target_set), key=lambda a: -a["lines"]):
        s = a["sizes"]
        print(f"| {rel(a['path'], cwd)} | {a['lines']} | {s['template']} | {s['script']} | {s['style']} | {a['api']} | {a['watchers']} |")
    styles = {a["api"] for a in analyses.values()}
    if len(styles) > 1:
        counts = {s: sum(1 for a in analyses.values() if a["api"] == s) for s in styles}
        print(f"\nMixed API styles across the codebase: {', '.join(f'{k}: {v}' for k, v in sorted(counts.items()))}")

    # Per-file signals
    print("\n## Per-component signals\n")
    any_signal = False
    for a in sorted((analyses[p] for p in target_set), key=lambda a: -len(a["signals"])):
        if not a["signals"]:
            continue
        any_signal = True
        print(f"### {rel(a['path'], cwd)}\n")
        for cat, line, msg in sorted(a["signals"], key=lambda s: (s[0], s[1] or 0)):
            loc = f"{rel(a['path'], cwd)}:{line}" if line else rel(a["path"], cwd)
            print(f"- [{cat}] `{loc}`: {msg}")
        print()
    if not any_signal:
        print("No per-component signals.\n")

    # Cross-file reuse. Only report groups that involve at least one target,
    # so a scan of one file stays focused on that file.
    print("## Cross-file reuse candidates\n")
    helper_files = defaultdict(set)
    selector_files = defaultdict(set)
    for p, a in analyses.items():
        for h in a["helpers"]:
            helper_files[h].add(p)
        for s in a["selectors"]:
            selector_files[s].add(p)
    dup_helpers = sorted(
        ((h, fs) for h, fs in helper_files.items() if len(fs) >= MIN_DUP_FILES and fs & target_set),
        key=lambda x: -len(x[1]))
    if dup_helpers:
        print("Helpers defined with the same name in several components (compare bodies; identical or near-identical ones belong in a shared util or composable):\n")
        for h, fs in dup_helpers[:25]:
            print(f"- `{h}` in {len(fs)} files: {', '.join(sorted(rel(f, cwd) for f in fs))}")
        print()
    # Group selectors by the exact set of files that style them. Copy-pasted
    # components share many selectors across the same files, and one line
    # per group ("14 classes shared by these 7 files") is the useful signal.
    css_groups = defaultdict(list)
    for sel, fs in selector_files.items():
        if len(fs) >= MIN_CSS_DUP_FILES and fs & target_set:
            css_groups[frozenset(fs)].append(sel)
    dup_css = sorted(css_groups.items(), key=lambda x: (-len(x[1]), -len(x[0])))
    if dup_css:
        print("CSS classes styled in several components' scoped styles, grouped by the files that share them "
              "(a shared base component or a global stylesheet candidate):\n")
        for fs, sels in dup_css[:10]:
            sels = sorted(sels)
            shown = ", ".join(f"`{x}`" for x in sels[:8]) + (f" +{len(sels) - 8} more" if len(sels) > 8 else "")
            print(f"- {len(sels)} classes in the same {len(fs)} files ({', '.join(sorted(rel(f, cwd) for f in fs))}): {shown}")
        print()
    load_state = sorted(rel(p, cwd) for p, a in analyses.items() if a["has_load_state"])
    if len(load_state) >= 3:
        print(f"Hand-rolled `loading` + `error` refs in {len(load_state)} components (a data-loading composable candidate): {', '.join(load_state)}\n")
    if not (dup_helpers or dup_css or len(load_state) >= 3):
        print("None found.\n")

    # Routing
    router_files = [Path(r) for r in args.router] if args.router else find_router_files(reuse_root)
    eager = eager_routes(router_files)
    # Views that nothing imports are either dead code or a forgotten route
    all_sources = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in list(reuse_root.rglob("*.js")) + list(reuse_root.rglob("*.ts")) + corpus_paths
        if "node_modules" not in p.parts) if reuse_root.is_dir() else ""
    orphans = [p for p in corpus_paths
               if p.parent.name in {"views", "pages"}
               # match import paths only, so a component's own `name: 'X'` doesn't count
               and not re.search(rf"(?:from|import\()\s*['\"][^'\"]*/{re.escape(p.stem)}(?:\.vue)?['\"]", all_sources)]
    if eager or orphans:
        print("## Routing\n")
    for p in orphans:
        print(f"- `{rel(p, cwd)}` is never imported or routed (dead code, or a page that was never wired up)")
    if orphans:
        print()
    if eager:
        print(f"{len(eager)} route component(s) are imported eagerly, so every page ships in the initial bundle "
              f"(lazy-load with `component: () => import('...')`):\n")
        for f, name, src in eager:
            print(f"- `{rel(f, cwd)}`: {name} from '{src}'")
        print()


if __name__ == "__main__":
    main()
