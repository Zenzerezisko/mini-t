# First address, first backup · protocol 1.0.0

**Question.** When a beginner reaches an Ethereum receiving address, what has the wallet already explained about recovering access? Publish elapsed time alongside the guidance they actually saw.

**Rule lock.** The authoritative tests and weights are in [rubric.json](rubric.json). Tag `rules-v1.0.0` freezes this method before the first participant run. The team had already scoped three providers using published help pages. This is a prospective lock for new measurements. The earlier exploratory workbook used a four-check subtotal. Use v1.0.0 for new scoring. These pilot weights are a project decision, subject to LIGHT UP’s review and community poll.

## Scope and responsibilities

Include self-custody Chrome desktop extensions available to a user in Germany that offer a new local recovery-phrase wallet and native Ethereum receiving. The planned sample is MetaMask, Phantom and Rabby. A participant confirms eligibility against the installed release. Compare the phrase route across the three. Other recovery models, mobile apps and Bitcoin-only wallets need their own cohort.

Use a new, empty browser profile and wallet for each tester and product. Set Chrome to German, keep device and browser version consistent per person and record any language fallback. One person tests the three in a fixed order. A second person runs them in reverse and records independent observations before comparing notes. Use anonymous session IDs such as T1 and T2.

People operate the wallets. The collector reads public pages. Use local notes, a stopwatch and a private offline backup. Record timings, safe UI wording and whether a step was completed. Keep words, keys, addresses, passwords, personal data and screenshots out of the repository. Nobody needs to transfer funds or sign a transaction.

## The run

1. Start the stopwatch at the click on the official download link. Select the fresh phrase-based wallet route. Follow the normal onboarding path, read the prompts, and complete an offered backup on its first appearance. Do not deliberately skip a prompt to improve time. Keep recording when either milestone occurs.
2. Record **T-address** at the first view of the complete Ethereum receiving address or its receive QR with the full address available to inspect. Record exactly which A01–A04 messages were available in the ordinary path by then. Credit wording shown onscreen, including a panel the normal setup requires the user to open. A linked article the tester could have sought separately earns no early-guidance point.
3. Record **T-backup** when the tester privately records the phrase offline and finishes the in-app backup step available at that point. If the app offers no backup during onboarding, find the address first, then seek backup from Home. Record whether the app asked for a word check, an acknowledgment, or neither. This measures completion of the observed backup step. Successful restoration would require a separate test.
4. End the timed onboarding observation at **600 seconds**. Keep each actual milestone, leave unobserved times blank, and record why. A completed timeout on an otherwise working, in-scope setup earns No on B01. An unrelated network failure or unavailable installer is Blocked. Every successful run within the window earns the same B01 points.
5. Verify the copy control privately. Then perform B04–B12 in numeric order. Start each named Home/help search from the specified location with a fresh 120-second timer. The copy, language and fee observations are simple inspections. Allow up to 120 seconds per fee flow. Stop at the first authorization boundary. For the send test use Ethereum/ETH and a second empty test receiving address if needed. For the swap preview use ETH to USDC on Ethereum, with 0.001 ETH as the fixed nominal input if requested. Record a balance gate as Blocked if it prevents inspection of the fee evidence.
6. Record the supporting log line for each result. For E01–E04 save a public URL, retrieval date, relevant version/scope, a short paraphrase and your review decision. A second reviewer checks the public evidence once per extension version. Reuse that reviewed record across testers of the same version.

## Scoring and uncertainty

Each check is worth five points. A covers four guidance checks (20). B covers twelve usability and feature checks (60). E covers four public-evidence checks (20). Focus C defines eligibility and keeps evidence current. The quality of our collector does not change a wallet's score.

| Status | When to use it | Calculation |
|---|---|---|
| Yes | The specified evidence satisfies the rule. | Five earned points. |
| No | A completed observation shows the rule was missed, including an expired task window on a functioning path. For public-evidence criteria use affirmative contrary evidence. | Zero earned, five resolved. |
| Blocked | A balance gate, external error or other prerequisite prevents observation. Give the blocker. | Five unresolved. |
| Unverified | The observation is missing, inconclusive, disputed, or a reliable public source could not be found. | Five unresolved. |
| Out of scope | The product fails the cohort entry rules. Set `eligible` to false for that run and give a reason in the log. | No product score or range. |

Show earned points, unresolved points, **possible range** and **coverage**. A definitive total requires all 100 points to be resolved. Keep the same denominator for all eligible runs. Example with synthetic data: eight Yes, two No, ten unresolved gives 40 earned, 50 unresolved, 50% coverage and a 40–90 range. A score of zero with full evidence and an untouched run are different.

Report both independent runs, their anonymous IDs, installed versions and blocking conditions. For each disagreement, retain both original observations and explain what a reviewer could reproduce. Avoid a product ranking from incomplete or mixed-version runs. This pilot measures accessible guidance, observable features and documentation. It does not certify overall wallet security.

## Beginner wording for the four recovery checks

- **Recover access.** The recovery phrase can open your wallet on another device. A helpful setup tells you what the words are for before you give anyone your receiving address.
- **Know the fallback.** The password usually unlocks this installation. For a phrase-based wallet, find out what you would need if the device and password disappeared. A new password alone may leave the wallet out of reach.
- **Make an offline backup.** Follow the wallet's instructions for recording the phrase somewhere private and offline. If the only copy is on a lost device, you may lose access with it.
- **Know what to share.** A receiving address is designed to be shared. Anyone who gets the recovery phrase could control the wallet. Look for an explicit warning when the words appear.

Ask a peer from another team to explain each item back without seeing the rubric. Log misunderstood wording and the date. Improve editorial copy separately from the frozen scoring rules.

## Revisions and maintenance

Keep the tag immutable. If a rule needs to change, record what changed and why, issue a new version, and separately rerun the affected tests across the whole cohort. A new extension version, changed setup documentation or new audit triggers human review. Check monthly in quieter periods. Report minutes spent on setup, each product and peer review so LIGHT UP can estimate maintenance effort.

Sources: [LIGHT UP participant materials](https://mini-hackathon-judge.vercel.app/docs/participant-materials.zip) · [Wallet track](https://github.com/andi-lightup/lightup-tbc-hackathon/blob/main/tracks/02-wallet.md) · [Testing methodology](https://lightupkryptos.de/so-testen-wir/).
