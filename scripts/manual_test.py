import json
import webbrowser
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from score import score

ROOT = Path(__file__).resolve().parents[1]
RUBRIC_PATH = ROOT / "rubric.json"
RUNS_DIR = ROOT / "runs"
REPORTS_DIR = ROOT / "reports"
WALLETS = {"1": "MetaMask", "2": "Phantom", "3": "Rabby"}


def ask(label, required=False):
    while True:
        value = input(f"{label}: ").strip()
        if value or not required:
            return value
        print("This field is required.")


def ask_choice(label, options):
    while True:
        value = input(f"{label} ({' / '.join(options)}): ").strip().lower()
        if value in options:
            return value
        print("Please choose one of the listed options.")


def choose_wallet(already_tested):
    while True:
        print("\nChoose a wallet to evaluate:")
        for key, name in WALLETS.items():
            suffix = "  ✓ tested" if name in already_tested else ""
            print(f"{key}. {name}{suffix}")
        choice = ask_choice("Wallet", tuple(WALLETS))
        wallet = WALLETS[choice]
        if wallet in already_tested:
            print("Bruh, you just tested that wallet. Pick something else.")
            continue
        return wallet


def collect_test(test):
    print(f"\n{test.get('id', '')} — {test.get('name', '')}")
    print(test.get("question", test.get("rule", "")))
    if test.get("instruction"):
        print("What to do:", test["instruction"])
    print("\nRating guide:")
    print("Rate from 1–5. The website displays the converted score out of 10.")
    print("1 = Failed | 2 = Poor | 3 = Adequate | 4 = Good | 5 = Excellent")
    print("Choose blocked / unverified if you cannot fairly rate this test.")
    outcome = ask_choice("Outcome", ("1", "2", "3", "4", "5", "blocked", "unverified"))
    rating = int(outcome) if outcome.isdigit() else None
    if rating is not None:
        outcome = "rated"
    remark = ask("Optional remark")
    return {"outcome": outcome, "rating": rating, "remark": remark}


def run_wallet(wallet, rubric, session_id):
    print(f"\n{'=' * 52}\n STARTING {wallet.upper()} EVALUATION\n{'=' * 52}")
    tester = ask("Tester ID (optional)")
    version = ask("Wallet extension version (optional)")
    browser = ask("Browser used (e.g. Brave)")

    observations = {}
    print("\n--- COMMON EVALUATION CRITERIA ---")
    for category in rubric["categories"]:
        print(f"\n### {category['name']} ###")
        for criterion in category["criteria"]:
            observations[criterion["id"]] = collect_test(criterion)

    print(f"\n--- {wallet.upper()} SPECIFIC CHECKS ---")
    print("These wallet-specific checks are reported separately and do not affect the common score.")
    custom_observations = {}
    for test in rubric["wallet_specific"][wallet]:
        custom_observations[test["id"]] = collect_test(test)

    run = {
        "rubric_version": rubric["version"],
        "session_id": session_id,
        "eligible": True,
        "tester_id": tester,
        "wallet": wallet,
        "extension_version": version,
        "browser": browser,
        "test_date": datetime.now().isoformat(timespec="seconds"),
        "observations": observations,
        "wallet_specific_tests": custom_observations,
    }
    result = score(rubric, run)
    RUNS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = RUNS_DIR / f"{wallet.lower()}_{timestamp}.json"
    output_path.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n--- WALLET SUMMARY ---")
    print(f"{wallet}: {result['earned_points']:.1f}/100 earned so far")
    print(f"Coverage: {result['coverage_percent']}% ({result['rated_tests']}/{result['total_tests']})")
    print("\nEvaluation criteria are now saved. You can add another wallet to compare.")
    return output_path


def main():
    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
    session_id = uuid4().hex
    tested = []

    print("\n====================================================")
    print(" LIGHT UP · WALLET EVALUATION")
    print("====================================================\n")
    print("Use an EMPTY wallet only.")
    print("Never enter, copy, photograph, or share a recovery phrase or private key.")
    print("Do not broadcast transactions or approve real signatures during testing.\n")

    wallet = choose_wallet(tested)
    while True:
        run_wallet(wallet, rubric, session_id)
        tested.append(wallet)
        if len(tested) == len(WALLETS):
            print("\nAll three wallets have been evaluated. Preparing the comparison report.")
            break
        print("\nWould you like to compare it with another wallet?")
        compare = ask_choice("Compare another wallet", ("yes", "no", "y", "n"))
        if compare in ("no", "n"):
            break
        wallet = choose_wallet(tested)

    try:
        from report_matrix import build
        html_path, csv_path = build(session_id=session_id)
        print("\n====================================================")
        print(" YOUR EVALUATION WEBSITE IS READY")
        print("====================================================")
        print(f"Wallets compared: {', '.join(tested)}")
        print(f"Website report: {html_path}")
        print(f"CSV export: {csv_path}")
        print("\nOpening the evaluation report in your browser...")
        webbrowser.open(html_path.resolve().as_uri())
    except Exception as error:
        print(f"Could not generate the website report: {error}")
        print("You can retry with: python scripts/report_matrix.py")


if __name__ == "__main__":
    main()
