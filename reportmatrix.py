"""Generate a polished, self-contained HTML wallet evaluation report."""
import csv
import json
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = ROOT / "runs"
REPORTS_DIR = ROOT / "reports"
RUBRIC = json.loads((ROOT / "rubric.json").read_text(encoding="utf-8"))
WALLETS = ["MetaMask", "Phantom", "Rabby"]


def latest_runs(session_id=None):
    found = {}
    if not RUNS_DIR.exists():
        return found
    for path in sorted(RUNS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        wallet = data.get("wallet")
        if (wallet in WALLETS and data.get("rubric_version") == RUBRIC["version"]
                and (session_id is None or data.get("session_id") == session_id)):
            found[wallet] = (path, data)
    return found


def criterion_title(criterion):
    return criterion.get("name") or criterion.get("label") or criterion.get("rule") or criterion.get("question") or criterion["id"]


def rating10(item):
    if item.get("outcome") == "rated" and isinstance(item.get("rating"), int):
        return item["rating"] * 2
    return item.get("outcome", "Not tested")


def criterion_points(criterion, observation):
    if observation.get("outcome") != "rated":
        return None
    # Original 1–5 scale is normalized to 0–100% of the criterion weight.
    return float(criterion["points"]) * (int(observation["rating"]) - 1) / 4


def category_result(category, observations):
    maximum = sum(float(c["points"]) for c in category["criteria"])
    earned = 0.0
    unresolved = 0.0
    for criterion in category["criteria"]:
        item = observations.get(criterion["id"], {"outcome": "unverified"})
        points = criterion_points(criterion, item)
        if points is None:
            unresolved += float(criterion["points"])
        else:
            earned += points
    if unresolved:
        return f"{earned:.1f}–{earned + unresolved:.1f} / {maximum:.0f}", earned, maximum, False
    return f"{earned:.1f} / {maximum:.0f}", earned, maximum, True


def overall_result(observations):
    earned = 0.0
    unresolved = 0.0
    for category in RUBRIC["categories"]:
        for criterion in category["criteria"]:
            points = criterion_points(criterion, observations.get(criterion["id"], {}))
            if points is None:
                unresolved += float(criterion["points"])
            else:
                earned += points
    if unresolved:
        return f"{earned:.1f}–{earned + unresolved:.1f}", earned, False
    return f"{earned:.1f}", earned, True


def score_class(value):
    if isinstance(value, int):
        return "score-high" if value >= 8 else "score-mid" if value >= 6 else "score-low"
    return "score-pending"


def build(session_id=None):
    REPORTS_DIR.mkdir(exist_ok=True)
    runs = latest_runs(session_id)
    if not runs:
        raise RuntimeError("No wallet results found for this comparison session.")
    selected = [w for w in WALLETS if w in runs]
    generated = datetime.now().strftime("%d %B %Y · %H:%M")

    # CSV companion, with only wallets from this session.
    headers = ["Evaluation criterion"] + selected
    rows = []
    for category in RUBRIC["categories"]:
        for criterion in category["criteria"]:
            row = [f"{criterion['id']} — {criterion_title(criterion)} (/10)"]
            for wallet in selected:
                item = runs[wallet][1].get("observations", {}).get(criterion["id"], {})
                value = rating10(item)
                row.append(f"{value}/10" if isinstance(value, int) else str(value).title())
            rows.append(row)
        row = [f"{category['name']} (weighted)"]
        for wallet in selected:
            value, _, _, _ = category_result(category, runs[wallet][1].get("observations", {}))
            row.append(value)
        rows.append(row)
    total = ["OVERALL SCORE (/100)"]
    for wallet in selected:
        value, _, complete = overall_result(runs[wallet][1].get("observations", {}))
        total.append(f"{value} / 100" + ("" if complete else " · pending"))
    rows.append(total)
    csv_path = REPORTS_DIR / "comparison_matrix.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    # Score cards
    cards = []
    for wallet in selected:
        run = runs[wallet][1]
        final, earned, complete = overall_result(run.get("observations", {}))
        score_label = f"{final} <small>/ 100</small>" if complete else f"{final} <small>/ 100 · range</small>"
        meta = " · ".join(filter(None, [run.get("extension_version"), run.get("browser")])) or "Test details not recorded"
        cards.append(f'''<article class="wallet-card"><div class="wallet-top"><span class="eyebrow">WALLET ASSESSED</span><span class="status">{'COMPLETE' if complete else 'PARTIAL'}</span></div><h2>{escape(wallet)}</h2><div class="big-score">{score_label}</div><div class="meter"><span style="width:{max(0,min(100,earned)):.1f}%"></span></div><p class="muted">{escape(meta)}</p></article>''')

    # Detailed evaluation matrix, criteria first, category summary rows.
    table_head = "".join(f"<th>{escape(w)}</th>" for w in selected)
    body_rows = []
    for category in RUBRIC["categories"]:
        body_rows.append(f'<tr class="category-row"><th colspan="{len(selected)+1}">{escape(category["name"])}</th></tr>')
        for criterion in category["criteria"]:
            cells = []
            for wallet in selected:
                item = runs[wallet][1].get("observations", {}).get(criterion["id"], {})
                value = rating10(item)
                if isinstance(value, int):
                    cell = f'<span class="rating-pill {score_class(value)}">{value}<small>/10</small></span>'
                else:
                    cell = f'<span class="pending">{escape(str(value).replace("_", " ").title())}</span>'
                cells.append(f"<td>{cell}</td>")
            body_rows.append(f'<tr><td><span class="criterion-id">{escape(criterion["id"])}</span><span class="criterion-name">{escape(criterion_title(criterion))}</span></td>{"".join(cells)}</tr>')
        category_cells = []
        for wallet in selected:
            value, _, _, _ = category_result(category, runs[wallet][1].get("observations", {}))
            category_cells.append(f"<td class=\"category-score\">{escape(value)}</td>")
        body_rows.append(f'<tr class="subtotal"><td>Category score</td>{"".join(category_cells)}</tr>')
    final_cells = []
    for wallet in selected:
        value, _, complete = overall_result(runs[wallet][1].get("observations", {}))
        final_cells.append(f'<td class="final-cell">{escape(value)}<small> / 100{" · pending" if not complete else ""}</small></td>')
    body_rows.append(f'<tr class="grand-total"><td>FINAL SCORE</td>{"".join(final_cells)}</tr>')

    wallet_specific_sections = []
    for wallet in selected:
        custom = runs[wallet][1].get("wallet_specific_tests", {})
        tests = RUBRIC.get("wallet_specific", {}).get(wallet, [])
        if not tests:
            continue
        entries = []
        for test in tests:
            item = custom.get(test["id"], {})
            value = rating10(item)
            label = f"{value}/10" if isinstance(value, int) else str(value).replace("_", " ").title()
            entries.append(f'<div class="feature-row"><span>{escape(test["name"])}</span><b>{escape(label)}</b></div>')
        wallet_specific_sections.append(f'<details><summary>{escape(wallet)} · wallet-specific checks</summary>{"".join(entries)}<p class="muted tiny">These checks are shown separately and do not affect the common score.</p></details>')

    comparison_note = "Individual wallet results are shown below." if len(selected) == 1 else "All wallets shown were assessed in this testing session using the same common criteria."
    title = "Evaluation report"
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#101827"><title>{title} — Wallet Assessment</title>
<style>
:root{{--ink:#eaf0f6;--muted:#9ba9ba;--bg:#0b1220;--panel:#111d2e;--panel2:#152338;--line:#26364b;--lime:#c8f169;--cyan:#68d5cf;--orange:#ffbf69}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(ellipse at 85% -10%,#21364b 0,transparent 35%),var(--bg);color:var(--ink);font:15px/1.6 Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif}}.shell{{max-width:1180px;margin:auto;padding:34px 26px 70px}}.topbar{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:18px}}.brand{{font-weight:800;letter-spacing:.16em;font-size:12px;color:var(--lime)}}.tag{{font-size:11px;color:var(--muted);letter-spacing:.14em}}.hero{{padding:54px 0 34px;max-width:850px}}.kicker{{color:var(--cyan);font-size:11px;letter-spacing:.2em;font-weight:800}}h1{{font-size:clamp(38px,6vw,68px);line-height:1.02;letter-spacing:-.055em;margin:12px 0 14px}}.hero p{{font-size:18px;color:#b8c5d3;max-width:690px;margin:0}}.hero strong{{color:var(--lime)}}.meta-line{{margin-top:22px;color:var(--muted);font-size:12px;letter-spacing:.06em}}.section-head{{display:flex;justify-content:space-between;align-items:end;gap:18px;margin:32px 0 16px}}h2.section-title{{font-size:22px;margin:0;letter-spacing:-.03em}}.section-sub{{color:var(--muted);font-size:13px;margin:3px 0 0}}.cards{{display:grid;grid-template-columns:repeat({min(3,len(selected))},minmax(0,1fr));gap:14px}}.wallet-card{{background:linear-gradient(145deg,#17263a,#101b2b);border:1px solid #2b3d52;border-radius:16px;padding:22px;min-width:0}}.wallet-top{{display:flex;justify-content:space-between;align-items:center}}.eyebrow{{font-size:10px;letter-spacing:.16em;color:var(--muted);font-weight:700}}.status{{font-size:9px;letter-spacing:.12em;color:var(--lime);border:1px solid #526b38;border-radius:99px;padding:4px 8px}}.wallet-card h2{{font-size:22px;margin:12px 0 2px}}.big-score{{font-size:46px;font-weight:800;letter-spacing:-.06em;color:var(--lime);line-height:1.2}}.big-score small{{font-size:15px;color:var(--muted);letter-spacing:0}}.meter{{height:5px;background:#29384a;border-radius:99px;margin:14px 0 12px;overflow:hidden}}.meter span{{display:block;height:100%;background:linear-gradient(90deg,var(--cyan),var(--lime));border-radius:99px}}.muted{{color:var(--muted);font-size:12px}}.matrix-wrap{{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:#0f1a2a}}table{{border-collapse:collapse;width:100%;min-width:{600+len(selected)*150}px}}thead th{{background:#17263a;color:#aab8c8;font-size:11px;text-transform:uppercase;letter-spacing:.1em;padding:15px;text-align:left}}td{{padding:13px 15px;border-top:1px solid #223147;vertical-align:middle}}td:first-child{{min-width:270px}}.category-row th{{background:#1b2b40;color:var(--cyan);text-align:left;padding:12px 15px;font-size:12px;letter-spacing:.08em;text-transform:uppercase}}.criterion-id{{display:inline-block;color:var(--lime);font:700 11px ui-monospace,monospace;width:38px}}.criterion-name{{font-size:13px}}.rating-pill{{display:inline-flex;align-items:baseline;gap:2px;border-radius:8px;padding:5px 9px;font-weight:800;font-size:15px}}.rating-pill small{{font-size:10px;font-weight:600;opacity:.7}}.score-high{{color:#d8f6a0;background:#293d2a}}.score-mid{{color:#ffe0a6;background:#493a25}}.score-low{{color:#ffb0a9;background:#4b2d32}}.pending{{color:var(--muted);font-size:12px}}.subtotal td{{background:#111f31;color:#c3d0de;font-weight:700;font-size:12px}}.category-score{{font-variant-numeric:tabular-nums}}.grand-total td{{background:#263a35;border-top:1px solid #59724a;font-weight:900;color:var(--lime);padding-top:17px;padding-bottom:17px}}.final-cell{{font-size:21px;font-variant-numeric:tabular-nums}}.final-cell small{{font-size:11px;color:#c0d0c0}}.premium{{margin:24px 0 10px;padding:20px 22px;border:1px solid #52623e;border-radius:14px;background:linear-gradient(110deg,#1c2a27,#172235);display:flex;justify-content:space-between;align-items:center;gap:20px}}.premium b{{color:var(--lime);font-size:14px}}.premium p{{margin:3px 0 0;color:#aab9c5;font-size:12px}}.premium-mark{{font-size:10px;letter-spacing:.14em;color:var(--lime);border:1px solid #526b38;border-radius:99px;padding:7px 10px;white-space:nowrap}}.fineprint{{color:var(--muted);font-size:11px;margin:12px 0 0}}details{{border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-top:10px;background:#101b2b}}summary{{cursor:pointer;font-weight:700;font-size:13px}}.feature-row{{display:flex;justify-content:space-between;border-top:1px solid var(--line);padding:10px 0;font-size:13px}}.feature-row:first-of-type{{margin-top:10px}}.feature-row b{{color:var(--cyan)}}.tiny{{font-size:11px}}footer{{border-top:1px solid var(--line);margin-top:50px;padding-top:18px;color:#718197;font-size:11px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}@media(max-width:760px){{.shell{{padding:22px 15px 48px}}.hero{{padding:40px 0 24px}}.cards{{grid-template-columns:1fr}}.section-head{{display:block}}.premium{{align-items:flex-start;flex-direction:column}}}}
</style></head><body><main class="shell"><div class="topbar"><div class="brand">LIGHT UP · WALLET INTELLIGENCE</div><div class="tag">INDEPENDENT EVALUATION</div></div>
<header class="hero"><div class="kicker">WALLET PERFORMANCE / SECURITY / USABILITY</div><h1>{title}<br><span style="color:var(--lime)">Clarity before custody.</span></h1><p>A structured look at how clearly a wallet guides people through setup, recovery, receiving, assets and transaction decisions. <strong>Evidence over assumptions.</strong></p><div class="meta-line">GENERATED {escape(generated.upper())} &nbsp;·&nbsp; {len(selected)} WALLET{'S' if len(selected)>1 else ''} ASSESSED &nbsp;·&nbsp; {sum(len(c['criteria']) for c in RUBRIC['categories'])} COMMON CRITERIA</div></header>
<div class="section-head"><div><h2 class="section-title">Performance snapshot</h2><p class="section-sub">Weighted score based on the shared evaluation rubric.</p></div><span class="tag">SCORE / 100</span></div><section class="cards">{"".join(cards)}</section>
<div class="section-head"><div><h2 class="section-title">Evaluation matrix</h2><p class="section-sub">{escape(comparison_note)} Each criterion is displayed on a 10-point scale.</p></div></div><div class="matrix-wrap"><table><thead><tr><th>Evaluation criteria</th>{table_head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>
<div class="premium"><div><b>Want to go beyond the score?</b><p>For the detailed report: please buy the premium pack.</p></div><span class="premium-mark">DETAILED REPORT · PREMIUM</span></div>
<p class="fineprint">Method note: the original 1–5 assessment is displayed as 2–10. Weighted overall scores use the rubric's criterion weights. Pending or unverified checks are shown as score ranges and are not treated as confirmed results.</p>
{''.join(wallet_specific_sections)}
<footer><span>LIGHT UP WALLET EVALUATION · INTERNAL ASSESSMENT</span><span>Generated locally from recorded test observations</span></footer></main></body></html>'''
    html_path = REPORTS_DIR / "evaluation_report.html"
    html_path.write_text(html, encoding="utf-8")
    return html_path, csv_path


if __name__ == "__main__":
    html_path, csv_path = build()
    print(f"Website report: {html_path}")
    print(f"CSV export: {csv_path}")
