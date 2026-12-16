"""OrbitRemit -- the fee statement on its country page (Round 9, reports/09-fees-timing.md).

OrbitRemit's converter pages state no fee. Its country pages (`/tonga`, `/fiji`) do, in a FAQ
answer: "Sending TOP from Australia or New Zealand with OrbitRemit costs just $4 per
transaction, and transfers over $10,000 are fee-free. ..." The same page's footnote states:
"First transfer is fee-free: The fee-free promotion is valid on your first transfer only and
applies when you pay via bank transfer or PayID. ..."

**The statement is recorded, never applied as `fee`** (maintainer decision 2026-12-11, option
A). The converter's rates are new-customer rates (promotional on the first $500, blended
above it), and a new customer's first transfer is fee-free. The $4 is what a returning
customer pays, and the page does not say which rate a returning customer gets. Putting $4 on
a converter row would describe a price no customer pays. The statement also does not say
which currency "$4" is in, or which payment method it applies to.

Each run fetches and archives the country page and stores the wording verbatim in the v0.6
fields `fee_statement*`. A missing page or wording leaves `fee_statement` null with the
reason in `status_detail`; it never stops the rate rows from being written.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "orbitremit"

# Destination currency -> (country page, country name as the page's FAQ writes it).
COUNTRY_PAGES = {
    "TOP": ("https://www.orbitremit.com/tonga", "Tonga"),
    "FJD": ("https://www.orbitremit.com/fiji", "Fiji"),
    "WST": ("https://www.orbitremit.com/samoa", "Samoa"),  # Round 11
}

# The footnote's label and the sentence that conditions it, exactly as served on 2026-12-10.
FIRST_TRANSFER_LABEL = "First transfer is fee-free"
FIRST_TRANSFER_SENTENCE_RE = re.compile(
    r"(The fee-free promotion is valid on your first transfer only and applies when you pay via "
    r"[^.<\"]*\.)"
)
SEPARATOR = " | "


def _faq_answer_re(country: str) -> re.Pattern:
    # The FAQPage JSON-LD, unescaped form: "name":"How much does it cost to send money to
    # Tonga?","acceptedAnswer":{"@type":"Answer","text":"..."}
    return re.compile(
        r'"name":"How much does it cost to send money to ' + re.escape(country)
        + r'\?","acceptedAnswer":\{"@type":"Answer","text":"((?:[^"\\]|\\.)*)"'
    )


def parse_fee_statement(html_text: str, country: str) -> str | None:
    """The FAQ cost answer and the first-transfer footnote, verbatim, joined by " | ".
    None if the cost answer is not on the page. The footnote is appended only if present."""
    m = _faq_answer_re(country).search(html_text)
    if not m:
        return None
    answer = json.loads(f'"{m.group(1)}"').strip()
    parts = [answer]
    f = FIRST_TRANSFER_SENTENCE_RE.search(html_text)
    if FIRST_TRANSFER_LABEL in html_text and f:
        parts.append(f"{FIRST_TRANSFER_LABEL}: {f.group(1)}")
    return SEPARATOR.join(parts)


@dataclass(frozen=True)
class FeeStatement:
    statement: str | None
    source_url: str | None
    sha256: str | None
    archive_path: str | None
    note: str  # one sentence for status_detail

    def fields(self) -> dict:
        return {
            "fee_statement": self.statement,
            "fee_statement_source_url": self.source_url,
            "fee_statement_raw_payload_sha256": self.sha256,
            "fee_statement_raw_payload_path": self.archive_path,
        }


def statement_from_archived(html_text: str, *, destination_currency: str, url: str, sha256: str,
                            archive_path: Path) -> FeeStatement:
    """Pure: an archived country page -> the FeeStatement for it."""
    _, country = COUNTRY_PAGES[destination_currency]
    rel = str(archive_path.relative_to(ARCHIVE_ROOT.parent))
    text = parse_fee_statement(html_text, country)
    if text is None:
        return FeeStatement(None, url, sha256, rel,
                            f"OrbitRemit's {country} page was archived but its FAQ answer on cost was not found; "
                            f"fee_statement is null.")
    return FeeStatement(text, url, sha256, rel,
                        f"OrbitRemit's {country} page states a fee (fee_statement, verbatim). It is not applied "
                        f"as this row's fee: the rate here is a new-customer rate, a new customer's first transfer "
                        f"is fee-free, and the page does not say which rate a returning customer gets.")


def fetch_fee_statement(destination_currency: str) -> FeeStatement:
    """Fetch and archive the corridor's country page. Never raises for a network, block or
    parse problem: it returns a FeeStatement with statement None and the reason."""
    if destination_currency not in COUNTRY_PAGES:
        return FeeStatement(None, None, None, None,
                            f"No OrbitRemit country page is mapped for {destination_currency}; no fee statement sought.")
    url, country = COUNTRY_PAGES[destination_currency]
    result = fetch_and_archive(PROVIDER_ID, url, expected=("How much does it cost to send money to",))
    rel = str(result.archive_path.relative_to(ARCHIVE_ROOT.parent))
    if result.connection_error is not None:
        return FeeStatement(None, url, result.sha256, rel,
                            f"Fee statement not read: connection failed fetching {url}: {result.connection_error}.")
    if result.challenge is not None:
        return FeeStatement(None, url, result.sha256, rel,
                            f"Fee statement not read: challenge page detected ({result.challenge!r}) at {url}.")
    if result.status_code != 200:
        return FeeStatement(None, url, result.sha256, rel,
                            f"Fee statement not read: HTTP {result.status_code} fetching {url}.")
    return statement_from_archived(result.body_text, destination_currency=destination_currency, url=url,
                                   sha256=result.sha256, archive_path=result.archive_path)


def attach(rows: list[dict], fs: FeeStatement) -> list[dict]:
    """Add the statement fields to every row, and its note to each observed row's status_detail.
    `fee` is never touched."""
    for r in rows:
        r.update(fs.fields())
        if r.get("availability_status") == "observed":
            r["status_detail"] = f"{r.get('status_detail') or ''} {fs.note}".strip()
    return rows
