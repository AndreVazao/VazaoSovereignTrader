# VST — Private-Use Product Intent and External Commercialisation Boundary

**Decision recorded:** 9 December 2026  
**Status:** Current product intent; review only if the owner explicitly changes direction.

## 1. Primary purpose

VazaoSovereignTrader (VST) is being developed primarily as a private, local-first system for the owner's personal use and, where deliberately configured, use by the owner's family.

The project is not being developed with a requirement to become a public SaaS, marketplace product, commercial API, or third-party agent skill. Product decisions, architecture, security controls and release priorities must continue to serve the private-use objective first.

## 2. Agensi.io invitation — opportunity only, no commitment

On 9 December 2026, the owner shared an unsolicited email from Agensi.io inviting the VST developer to package capabilities as marketplace skills for AI agents, potentially charging per use.

This invitation is recorded solely so the context and original intent are not lost. It does **not** constitute:
- acceptance of the invitation or agreement with Agensi.io;
- approval to publish VST code, capabilities, data, documentation or interfaces there;
- approval to create a commercial edition, public API, marketplace skill or paid integration;
- permission to grant any third party access to VST or its infrastructure.

No Agensi account, listing, integration, packaging effort, commercial plan or external disclosure is authorised by this note.

## 3. Default decision

The default is **do nothing commercially** and continue building VST for the owner and family.

Do not divert engineering time from first-install PAPER readiness to marketplace packaging. Do not add marketplace-specific dependencies, telemetry, remote access, public endpoints or third-party permissions in anticipation of a possible listing.

## 4. If the owner explicitly reconsiders in the future

Any future commercial or external distribution proposal requires a separate, explicit owner decision before work begins.

If authorised, assess a separately isolated product boundary rather than exposing the VST core. A possible limited offering could be restricted to public market observations and generated reports, with no access to:
- exchange credentials or private account endpoints;
- order placement, cancellation, transfers or withdrawals;
- the VST brain, strategies, risk state or execution controls;
- the Learning Vault, private datasets or family/user information;
- host files, local services or administrative capabilities.

These are safeguards for a hypothetical future assessment, not an approved roadmap item or a promise that such a product will be built.

Before any external release, require a threat model, data-flow review, licensing/IP review, supply-chain and isolation assessment, operational cost assessment, and explicit owner approval of the exact scope and destination.

## 5. Priority remains unchanged

The active priority remains completion of the first installable PAPER-only VST, followed by controlled acceptance on the target Windows 10 machine.

LIVE trading, private exchange onboarding and production activation of third-party connectors remain independently gated and are not made more permissive by this commercialisation note.

## 6. Change control

Only the owner can change this product intent. A marketplace email, third-party request, revenue opportunity, contributor suggestion or technical possibility must never be treated as implied consent.

When resuming this topic, read this document first and ask for an explicit decision before proposing implementation work.
