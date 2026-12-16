"""
Anne of Green Gables as a social network — full pipeline.

Run from the project root:   python3 src/pipeline.py
Outputs go to out/ (CSV, JSON, PNG). Every step is deterministic
(random baselines use fixed seeds), so the numbers in the write-up can be
regenerated exactly.

Steps
  1. load      : 38 chapter files -> paragraphs (chapter title dropped)
  2. mentions  : longest-first alias matching -> who is named in each paragraph
  3. edges     : three window definitions (sentence / paragraph / 3-paragraph)
  4. metrics   : Mac Carron & Kenna (2012) statistics + random baselines
  5. extras    : protagonist removal, robustness, gender mixing, growth by chapter
  6. export    : graph JSON for the interactive page, edge evidence for validation
"""
import glob, json, math, os, re, random, collections, itertools
import networkx as nx
import numpy as np
import pandas as pd

from characters import CHARACTERS, STOP_PHRASES, PLACE_NOUNS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "chapters")
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

INFO = {c[0]: {"name": c[1], "gender": c[2], "group": c[3]} for c in CHARACTERS}

# Published values, Mac Carron & Kenna (2012), Table 1, "all links" networks.
# l_rand = ln N / ln <k>, C_rand = <k>/N  (we use the same formulas).
EPICS = {
    "Beowulf": dict(N=74, k=4.45, l=2.37, l_rand=2.88, C=0.69, C_rand=0.06, giant=67.5, r=-0.10),
    "Táin":    dict(N=404, k=6.10, l=2.76, l_rand=3.32, C=0.82, C_rand=0.02, giant=98.5, r=-0.33),
    "Iliad":   dict(N=716, k=7.40, l=3.54, l_rand=3.28, C=0.57, C_rand=0.01, giant=98.7, r=-0.08),
}


# ---------------------------------------------------------------- 1. load
def load_paragraphs():
    rows = []
    for path in sorted(glob.glob(os.path.join(DATA, "*.utf8"))):
        ch = int(os.path.basename(path).split("-")[0])
        text = open(path, encoding="utf-8").read().replace("’", "'").replace("‘", "'")
        for phrase in STOP_PHRASES:                       # generic uses of a name (see characters.py)
            text = text.replace(phrase, "_" * len(phrase))
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for i, p in enumerate(paras[1:]):               # paras[0] is the chapter title
            rows.append({"chapter": ch, "para": i, "text": re.sub(r"\s*\n\s*", " ", p)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. mentions
def build_matcher():
    pairs = [(alias, cid) for cid, _, _, _, aliases in CHARACTERS for alias in aliases]
    pairs.sort(key=lambda x: -len(x[0]))                  # longest first
    pattern = re.compile("|".join(r"\b" + re.escape(a) + r"(?![\w])" for a, _ in pairs))
    lookup = {a: cid for a, cid in pairs}
    return pattern, lookup


PLACE_RE = re.compile(r"^'s?\s+(?:\w+\s+)?(?:" + "|".join(PLACE_NOUNS) + r")\b", re.I)


def find_mentions(text, pattern, lookup, keep_places=False):
    """Regex alternation is leftmost-then-first-alternative; because the
    alternatives are sorted longest-first, each span is claimed once by its
    longest alias. Possessives naming a place ("Mr. Bell's woods") are dropped."""
    out = []
    for m in pattern.finditer(text):
        if not keep_places and PLACE_RE.match(text[m.end():m.end() + 40]):
            continue
        out.append((m.start(), lookup[m.group(0)], m.group(0)))
    return out


def place_audit(df, pattern, lookup):
    rows = []
    for r in df.itertuples():
        for m in pattern.finditer(r.text):
            if PLACE_RE.match(r.text[m.end():m.end() + 40]):
                rows.append(dict(chapter=r.chapter, id=lookup[m.group(0)],
                                 context=r.text[max(0, m.start() - 30):m.end() + 40]))
    return pd.DataFrame(rows)


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?])["”]?\s+(?=["“]?[A-Z])', text) if s]


# ---------------------------------------------------------------- 3. edges
def edges_from_units(units):
    """units: iterable of (chapter, set_of_ids, evidence_text)."""
    w = collections.Counter(); first = {}; evidence = collections.defaultdict(list)
    for ch, ids, txt in units:
        for a, b in itertools.combinations(sorted(ids), 2):
            w[(a, b)] += 1
            first.setdefault((a, b), ch)
            if len(evidence[(a, b)]) < 3:
                evidence[(a, b)].append((ch, txt[:360]))
    return w, first, evidence


def make_graph(weights, nodes_seen, min_w=1):
    G = nx.Graph()
    G.add_nodes_from(sorted(nodes_seen))          # sorted: stable order across runs
    for (a, b), x in weights.items():
        if x >= min_w:
            G.add_edge(a, b, weight=x)
    return G


# ---------------------------------------------------------------- 4. metrics
def stats(G, label):
    N, E = G.number_of_nodes(), G.number_of_edges()
    k = 2 * E / N
    giant = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    l = nx.average_shortest_path_length(giant)
    C = nx.average_clustering(G)
    try:
        r = nx.degree_assortativity_coefficient(G)
    except Exception:
        r = float("nan")
    return dict(network=label, N=N, E=E, k=round(k, 2),
                l=round(l, 2), l_rand=round(math.log(N) / math.log(k), 2),
                C=round(C, 2), C_rand=round(k / N, 3),
                l_max=nx.diameter(giant), giant=round(100 * giant.number_of_nodes() / N, 1),
                r=round(r, 2), transitivity=round(nx.transitivity(G), 2))


def er_baseline(G, n=200, seed=1):
    """Simulated Erdős–Rényi graphs with the same N and E (check on the formulas)."""
    rng = random.Random(seed); N, E = G.number_of_nodes(), G.number_of_edges()
    ls, Cs = [], []
    for _ in range(n):
        R = nx.gnm_random_graph(N, E, seed=rng.randint(0, 10**9))
        gc = R.subgraph(max(nx.connected_components(R), key=len))
        ls.append(nx.average_shortest_path_length(gc)); Cs.append(nx.average_clustering(R))
    return dict(l_er_mean=round(np.mean(ls), 2), l_er_sd=round(np.std(ls), 2),
                C_er_mean=round(np.mean(Cs), 3), C_er_sd=round(np.std(Cs), 3))


def degree_fit(G):
    """Compare power-law vs exponential tails of the degree distribution."""
    import powerlaw
    deg = [d for _, d in G.degree() if d > 0]
    fit = powerlaw.Fit(deg, discrete=True, xmin=1, verbose=False)
    R, p = fit.distribution_compare("power_law", "exponential", normalized_ratio=True)
    R2, p2 = fit.distribution_compare("truncated_power_law", "power_law", nested=True)
    return dict(alpha=round(fit.power_law.alpha, 2), lambda_exp=round(fit.exponential.Lambda, 3),
                R_pl_vs_exp=round(R, 2), p_pl_vs_exp=round(p, 3),
                R_trunc_vs_pl=round(R2, 2), p_trunc_vs_pl=round(p2, 3))


# ---------------------------------------------------------------- 5. extras
def remove_protagonist(G, who="anne"):
    H = G.copy(); H.remove_node(who)
    comps = sorted(nx.connected_components(H), key=len, reverse=True)
    isolated = [INFO[n]["name"] for c in comps[1:] for n in c]
    s = stats(H, f"without {INFO[who]['name']}")
    s["components"] = len(comps); s["cut_off"] = "; ".join(sorted(isolated))
    return s


def robustness(G, seed=7, reps=200):
    """Giant-component share as nodes are removed: by degree (targeted) vs at random."""
    N = G.number_of_nodes(); out = []
    order = [n for n, _ in sorted(G.degree(), key=lambda x: (-x[1], x[0]))]   # ties broken by id
    H = G.copy()
    for i, n in enumerate([None] + order[:20]):
        if n: H.remove_node(n)
        gc = max((len(c) for c in nx.connected_components(H)), default=0)
        out.append(dict(removed=i, targeted=round(gc / N, 3)))
    rng = random.Random(seed)
    rand = np.zeros(21)
    for _ in range(reps):
        H = G.copy(); nodes = list(H.nodes()); rng.shuffle(nodes)
        for i, n in enumerate([None] + nodes[:20]):
            if n: H.remove_node(n)
            rand[i] += max((len(c) for c in nx.connected_components(H)), default=0) / N
    for i in range(21):
        out[i]["random"] = round(rand[i] / reps, 3)
    return pd.DataFrame(out)


def gender_mixing(G):
    cnt = collections.Counter(); wcnt = collections.Counter()
    for a, b, d in G.edges(data=True):
        key = "".join(sorted(INFO[a]["gender"] + INFO[b]["gender"]))
        cnt[key] += 1; wcnt[key] += d["weight"]
    nx.set_node_attributes(G, {n: INFO[n]["gender"] for n in G}, "gender")
    nF = sum(1 for n in G if INFO[n]["gender"] == "F")
    # expected share of FF edges if edges ignored gender (pairs drawn at random)
    N = G.number_of_nodes(); exp_FF = (nF * (nF - 1) / 2) / (N * (N - 1) / 2)
    # same, but with Anne's own ties removed (is the female core just Anne?)
    H = G.copy(); H.remove_node("anne")
    cntH = collections.Counter("".join(sorted(INFO[a]["gender"] + INFO[b]["gender"])) for a, b in H.edges())
    return dict(nodes_F=nF, nodes_M=N - nF, share_nodes_F=round(nF / N, 2),
                edges_FF=cnt["FF"], edges_FM=cnt["FM"], edges_MM=cnt["MM"],
                share_edges_FF=round(cnt["FF"] / G.number_of_edges(), 2),
                share_weight_FF=round(wcnt["FF"] / sum(wcnt.values()), 2),
                expected_FF_if_random=round(exp_FF, 2),
                gender_assortativity=round(nx.attribute_assortativity_coefficient(G, "gender"), 2),
                share_edges_FF_without_anne=round(cntH["FF"] / H.number_of_edges(), 2))


def growth(units_by_chapter, min_w):
    """Cumulative network after each chapter: how does Anne's world gather?"""
    rows = []; w = collections.Counter(); seen = set()
    for ch in sorted(units_by_chapter):
        for ids in units_by_chapter[ch]:
            seen |= ids
            for a, b in itertools.combinations(sorted(ids), 2):
                w[(a, b)] += 1
        G = make_graph(w, seen, min_w)
        G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])
        if G.number_of_edges() == 0:
            continue
        E = G.number_of_edges()
        anne_e = G.degree("anne") if "anne" in G else 0
        H = G.copy()
        if "anne" in H: H.remove_node("anne")
        gc_wo = max((len(c) for c in nx.connected_components(H)), default=0)
        rows.append(dict(chapter=ch, N=G.number_of_nodes(), E=E,
                         share_edges_touching_anne=round(anne_e / E, 2),
                         giant_share_without_anne=round(gc_wo / max(1, H.number_of_nodes()), 2),
                         C=round(nx.average_clustering(G), 2)))
    return pd.DataFrame(rows)


def gender_check(df, pattern, lookup):
    """For paragraphs naming exactly one character, count gendered pronouns.
    Flags any character whose hand-coded gender disagrees with the pronouns."""
    fem = re.compile(r"\b(she|her|hers|herself)\b", re.I); mas = re.compile(r"\b(he|him|his|himself)\b", re.I)
    tally = collections.defaultdict(lambda: [0, 0])
    for t in df.text:
        ids = {cid for _, cid, _ in find_mentions(t, pattern, lookup)}
        if len(ids) == 1:
            cid = ids.pop(); tally[cid][0] += len(fem.findall(t)); tally[cid][1] += len(mas.findall(t))
    rows = []
    for cid, (f, m) in tally.items():
        if f + m >= 3:
            guess = "F" if f > m else "M"
            rows.append(dict(id=cid, coded=INFO[cid]["gender"], she=f, he=m, pronoun_guess=guess,
                             agree=guess == INFO[cid]["gender"]))
    return pd.DataFrame(rows).sort_values("agree")


def dialogue_origin(para_units, G):
    """Share of each edge's supporting paragraphs that contain quoted speech.
    Tests the reading that peripheral ties are mostly made of TALK ABOUT people
    (Mac Carron & Kenna's 'speak about one another') rather than co-presence."""
    tot = collections.Counter(); dia = collections.Counter()
    for ch, ids, txt in para_units:
        q = "\u201c" in txt or '"' in txt
        for a, b in itertools.combinations(sorted(ids), 2):
            tot[(a, b)] += 1; dia[(a, b)] += q
    rows = []
    for a, b in G.edges():
        key = (a, b) if (a, b) in tot else (b, a)
        rows.append(dict(a=a, b=b, weight=tot[key], dialogue_share=dia[key] / tot[key],
                         min_degree=min(G.degree(a), G.degree(b))))
    d = pd.DataFrame(rows)
    d["tier"] = pd.cut(d.min_degree, [0, 5, 15, 100], labels=["peripheral (min degree<=5)", "middle (6-15)", "core (>15)"])
    return d.groupby("tier", observed=True).agg(edges=("a", "size"), mean_dialogue_share=("dialogue_share", "mean"),
                                              only_in_dialogue=("dialogue_share", lambda x: (x == 1).mean())).round(2).reset_index()


# ---------------------------------------------------------------- main
def main():
    df = load_paragraphs()
    pattern, lookup = build_matcher()

    # mentions table + alias audit
    ment = []
    for row in df.itertuples():
        for pos, cid, alias in find_mentions(row.text, pattern, lookup):
            ment.append(dict(chapter=row.chapter, para=row.para, id=cid, alias=alias))
    ment = pd.DataFrame(ment)
    ment.to_csv(os.path.join(OUT, "mentions.csv"), index=False)
    ment.groupby(["id", "alias"]).size().rename("hits").reset_index().to_csv(os.path.join(OUT, "alias_audit.csv"), index=False)
    place_audit(df, pattern, lookup).to_csv(os.path.join(OUT, "place_possessives_dropped.csv"), index=False)
    seen = set(ment.id)
    missing = [c[0] for c in CHARACTERS if c[0] not in seen]

    # units for each window definition
    para_units, sent_units, win_units = [], [], []
    para_ids = []
    for row in df.itertuples():
        ids = {cid for _, cid, _ in find_mentions(row.text, pattern, lookup)}
        para_ids.append(ids)
        para_units.append((row.chapter, ids, row.text))
        for s in sentences(row.text):
            sent_units.append((row.chapter, {cid for _, cid, _ in find_mentions(s, pattern, lookup)}, s))
    chapters = df.chapter.tolist()
    for i in range(len(df)):
        ids = set()
        for j in (i - 1, i, i + 1):                       # same chapter only
            if 0 <= j < len(df) and chapters[j] == chapters[i]:
                ids |= para_ids[j]
        win_units.append((chapters[i], ids, df.text[i]))

    results, graphs = [], {}
    defs = [("sentence", sent_units, 1), ("paragraph", para_units, 1),
            ("paragraph, weight>=2", para_units, 2), ("3-paragraph window", win_units, 1)]
    evidence_main = None
    for label, units, mw in defs:
        w, first, ev = edges_from_units(units)
        G = make_graph(w, seen, mw)
        G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])   # isolates carry no relational info
        graphs[label] = (G, first, ev)
        s = stats(G, f"Anne ({label})"); s.update(er_baseline(G, n=100))
        results.append(s)
        if label == "paragraph":
            evidence_main = (w, first, ev)

    G, first, ev = graphs["paragraph"]                    # MAIN network
    table = pd.DataFrame(results)
    table.to_csv(os.path.join(OUT, "metrics_by_definition.csv"), index=False)

    epics = pd.DataFrame([dict(network=k, **v) for k, v in EPICS.items()])
    cols = ["network", "N", "k", "l", "l_rand", "C", "C_rand", "giant", "r"]
    compare = pd.concat([table[table.network == "Anne (paragraph)"][cols], epics[cols]], ignore_index=True)
    compare.to_csv(os.path.join(OUT, "comparison_with_epics.csv"), index=False)

    wo = remove_protagonist(G); wo.update(er_baseline(nx.subgraph(G, [n for n in G if n != "anne"]).copy(), n=100))
    pd.DataFrame([wo]).to_csv(os.path.join(OUT, "without_anne.csv"), index=False)

    fit = degree_fit(G)
    dlg = dialogue_origin(para_units, G); dlg.to_csv(os.path.join(OUT, "dialogue_origin.csv"), index=False)
    print(dlg.to_string())
    rob = robustness(G); rob.to_csv(os.path.join(OUT, "robustness.csv"), index=False)
    gm = gender_mixing(G)
    gc = gender_check(df, pattern, lookup); gc.to_csv(os.path.join(OUT, "gender_check.csv"), index=False)

    # growth by chapter (paragraph definition)
    by_ch = collections.defaultdict(list)
    for ch, ids, _ in para_units:
        by_ch[ch].append(ids)
    grow = growth(by_ch, 1); grow.to_csv(os.path.join(OUT, "growth_by_chapter.csv"), index=False)

    # centrality table
    bet = nx.betweenness_centrality(G); eig = nx.eigenvector_centrality(G, weight="weight", max_iter=2000)
    cent = pd.DataFrame([dict(id=n, name=INFO[n]["name"], gender=INFO[n]["gender"], group=INFO[n]["group"],
                              degree=G.degree(n), strength=G.degree(n, weight="weight"),
                              betweenness=round(bet[n], 3), eigenvector=round(eig[n], 3),
                              mentions=int((ment.id == n).sum())) for n in G]).sort_values("degree", ascending=False)
    cent.to_csv(os.path.join(OUT, "centrality.csv"), index=False)

    # communities (for colouring/insight; Louvain with fixed seed)
    comms = nx.community.louvain_communities(G, weight="weight", seed=42)
    comm_of = {n: i for i, c in enumerate(sorted(comms, key=len, reverse=True)) for n in c}

    # validation sample: 40 random edges with their first evidence paragraph
    rng = random.Random(2026)
    sample = rng.sample(sorted(G.edges()), 40)
    pd.DataFrame([dict(a=INFO[a]["name"], b=INFO[b]["name"], weight=G[a][b]["weight"],
                       chapter=ev[(a, b) if (a, b) in ev else (b, a)][0][0],
                       evidence=ev[(a, b) if (a, b) in ev else (b, a)][0][1],
                       label_interaction_or_comention_or_error="", note="") for a, b in sample]
                 ).to_csv(os.path.join(OUT, "validation_round2_TO_LABEL.csv"), index=False)

    # export for the interactive page
    nodes = [dict(id=n, name=INFO[n]["name"], gender=INFO[n]["gender"], group=INFO[n]["group"],
                  community=comm_of[n], degree=G.degree(n), strength=G.degree(n, weight="weight"),
                  betweenness=round(bet[n], 3), first=int(ment[ment.id == n].chapter.min()),
                  mentions=int((ment.id == n).sum())) for n in G]
    links = []
    for a, b, d in G.edges(data=True):
        key = (a, b) if (a, b) in ev else (b, a)
        links.append(dict(source=a, target=b, weight=d["weight"], first=first[key],
                          evidence=[dict(ch=c, text=t) for c, t in ev[key][:2]]))
    titles = {int(os.path.basename(p).split("-")[0]):
              " ".join(w.lower() if i and w.lower() in {"a", "an", "the", "and", "of", "in", "is", "to", "at", "with", "for", "up"} else w.capitalize()
                       for i, w in enumerate(open(p, encoding="utf-8").read().split("\n")[0].strip().split()))
              for p in glob.glob(os.path.join(DATA, "*.utf8"))}
    json.dump(dict(nodes=nodes, links=links, chapters=titles,
                   stats=table.to_dict("records"), epics=EPICS, without_anne=wo,
                   gender=gm, degree_fit=fit, growth=grow.to_dict("records"),
                   robustness=rob.to_dict("records")),
              open(os.path.join(OUT, "graph.json"), "w"), ensure_ascii=False, indent=1)

    summary = dict(paragraphs=len(df), mentions=len(ment), characters_found=len(seen),
                   characters_in_dictionary=len(CHARACTERS), missing_from_text=missing,
                   nodes_main=G.number_of_nodes(), edges_main=G.number_of_edges(),
                   isolates_dropped=sorted(seen - set(G.nodes())),
                   degree_fit=fit, gender=gm, communities=[sorted(INFO[n]["name"] for n in c) for c in sorted(comms, key=len, reverse=True)])
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(table.to_string()); print(compare.to_string()); print(pd.DataFrame([wo]).T.to_string())
    print(grow.to_string()); print(rob.head(8).to_string()); print(gc.head(10).to_string())
    print(cent.head(15).to_string())


if __name__ == "__main__":
    main()
