# Security

Quarterdeck's demo holds no production customer data. The book in `data/fixtures` is synthetic and labelled. Do not point the live connectors at a production tenant without a review of what the process is allowed to read, and do not commit tokens.

## Reporting

Open a private security advisory on the forge that hosts the repository, or email the maintainer. Please include the version, the endpoint, and a minimal request. Do not include real customer payloads.

## Secrets

- Tokens live in the environment. `.env` is gitignored. `.env.example` has empty values.
- The Google Slides token, OpenAI key, and Anthropic key are read at call time and are not written into the deck.
- `ledger.json` contains the synthetic book for the account you generated. Treat a deck built from a live connector as customer data.

## Narrative polish

The default path does not call a model. If polish is on, the model may only rephrase. Any numeric token that was not already in the template is rejected and the template ships. The guard does not prove that a surviving number still refers to the same noun. Deck KPIs are rendered from the ledger in code, not from the model.

## Network

Live connectors and the Slides exporter call whatever base URL you set. The demo does not. Review those URLs before you enable them in a shared environment.
