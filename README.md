# Mini TBC · First address, first backup

LIGHT UP × TUM Blockchain Club · Challenge 2 · Software wallets · 28 November 2026

When a beginner first sees an Ethereum receiving address, what has the wallet already taught them about getting back in if they lose their computer?

## Frozen scoring rules

Use [protocol 1.0.0](PROTOCOL.md) and its [20 machine-readable checks](rubric.json). Each independently confirmed Yes earns five points. A confirmed No earns zero. A blocked or unverified check stays unresolved. Report a possible score range until every check has an answer.

| What the pilot measures | Points | Evidence |
|---|---:|---|
| Recovery guidance by the first address | 20 | Four observations from the fresh setup journey |
| Usability and features, the main focus | 60 | Twelve observations covering receiving, backup navigation, network and asset lookup, fee disclosure, language and support |
| Public evidence about the tested software | 20 | Four dated checks on release provenance, licence clarity, audit scope and security reporting |

Focus C supplies the inclusion rules, provider list and documentation monitor. Only the observable properties of the wallet contribute points. Publish both time to first address and time to saved backup, alongside the scores. Asking for a careful backup can take time.

**Status at rule lock.** Three candidate Chrome extensions, two planned testers, zero participant runs. Earlier desk research informed the project scope. The four beginner explanations and the peer comprehension exercise are in the protocol. No peer result has been recorded yet.

## Run a test

The human tester uses Chrome with a clean profile, a stopwatch and a new, empty wallet. Confirm eligibility in the protocol, then copy [the blank run](templates/run.json) into a local working file. Give it an anonymous session ID. Write your own observations into its evidence fields. Complete public-evidence fields with sources, dates and version scope. Store drafts under the Git-ignored `local/` directory.

The only programming requirement is Python 3.9 or later. From the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/score.py templates/run.json
python3 scripts/check_wallet_docs.py --state local/wallet-docs-state.json
```

The blank run returns 0% coverage, a possible range of 0–100 and a null final score. To score a participant run, pass its path in place of the template. The checker visits six public help articles, stores their extracted text locally, and flags changed or unavailable sources on subsequent runs. A flagged page is a prompt for human rechecking.

## Provider list

Use the Chrome desktop extension, recovery-phrase setup and Ethereum receiving flow for every eligible run. The sample was selected for this shared task. It is a three-provider pilot.

| Candidate | Published setup | Published receiving instructions |
|---|---|---|
| MetaMask | [New wallet](https://support.metamask.com/start/creating-a-new-wallet/) | [Copy an account address](https://support.metamask.com/configure/wallet/how-to-copy-your-metamask-account-public-address-/) |
| Phantom | [Recovery-phrase setup](https://help.phantom.com/articles/45135465489555) | [Receive crypto](https://help.phantom.com/articles/28355153389075) |
| Rabby | [Extension setup](https://support.rabby.io/en/articles/14120234-getting-started-with-rabby-extension) | [Receive tokens](https://support.rabby.io/en/articles/14124078-how-to-receive-tokens) |

Event references: [Participant materials](https://mini-hackathon-judge.vercel.app/resources) · [Wallet brief](https://github.com/andi-lightup/lightup-tbc-hackathon/blob/main/tracks/02-wallet.md) · [LIGHT UP methodology](https://lightupkryptos.de/so-testen-wir/).
