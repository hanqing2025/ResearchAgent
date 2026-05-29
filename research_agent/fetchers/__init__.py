from .acl_anthology import ACLAnthologyFetcher
from .base import BaseFetcher
from .dblp import DBLPFetcher
from .openreview import OpenReviewFetcher
from .semantic_scholar import SemanticScholarEnricher
from .usenix import USENIXFetcher


FETCHERS: dict[str, type[BaseFetcher]] = {
    "acl_anthology": ACLAnthologyFetcher,
    "dblp": DBLPFetcher,
    "openreview": OpenReviewFetcher,
    "usenix": USENIXFetcher,
}


ENRICHERS = {
    "semantic_scholar": SemanticScholarEnricher,
}


def create_fetcher(name: str) -> BaseFetcher:
    try:
        fetcher_cls = FETCHERS[name]
    except KeyError as exc:
        known = ", ".join(sorted(FETCHERS))
        raise ValueError(f"Unknown fetcher '{name}'. Known fetchers: {known}") from exc
    return fetcher_cls()


def create_enricher(name: str):
    try:
        enricher_cls = ENRICHERS[name]
    except KeyError as exc:
        known = ", ".join(sorted(ENRICHERS))
        raise ValueError(f"Unknown enricher '{name}'. Known enrichers: {known}") from exc
    return enricher_cls()
