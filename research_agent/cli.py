from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import AppConfig, load_config
from .models import Conference, RankedPaper


try:
    from rich.console import Console
    from rich.table import Table
except ModuleNotFoundError:
    Console = None
    Table = None


class PlainConsole:
    def print(self, *values, **_kwargs) -> None:
        print(*[_strip_rich_markup(str(value)) for value in values])


console = Console() if Console else PlainConsole()


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return
    config = load_config()
    args.func(args, config)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="research-agent",
        description="Fetch, filter, and summarize research papers by topic.",
    )
    subparsers = parser.add_subparsers(dest="command")

    list_parser = subparsers.add_parser("list-confs", help="List supported conferences.")
    list_parser.set_defaults(func=cmd_list_confs)

    models_parser = subparsers.add_parser("models", help="List OpenAI-compatible models from OPENAI_BASE_URL.")
    models_parser.set_defaults(func=cmd_models)

    fetch_parser = subparsers.add_parser("fetch", help="Fetch paper metadata into the local cache.")
    fetch_parser.add_argument("--conf", required=True, help="Conference key or comma-separated keys.")
    fetch_parser.set_defaults(func=cmd_fetch)

    filter_parser = subparsers.add_parser("filter", help="Rank cached papers by semantic relevance.")
    filter_parser.add_argument("--conf", required=True, help="Conference key.")
    filter_parser.add_argument("--topic", required=True, help="Research topic.")
    filter_parser.add_argument("--top-k", type=int, default=20, help="Number of papers to return.")
    filter_parser.add_argument("--output", type=Path, help="Optional JSON output path.")
    filter_parser.set_defaults(func=cmd_filter)

    summarize_parser = subparsers.add_parser("summarize", help="Rank papers and write a Markdown report.")
    summarize_parser.add_argument("--conf", required=True, help="Conference key.")
    summarize_parser.add_argument("--topic", required=True, help="Research topic.")
    summarize_parser.add_argument("--top-k", type=int, default=20, help="Number of papers to summarize.")
    summarize_parser.set_defaults(func=cmd_summarize)

    run_parser = subparsers.add_parser("run", help="Fetch metadata, rank papers, and write a report.")
    run_parser.add_argument("--conf", required=True, help="Conference key.")
    run_parser.add_argument("--topic", required=True, help="Research topic.")
    run_parser.add_argument("--top-k", type=int, default=20, help="Number of papers to summarize.")
    run_parser.set_defaults(func=cmd_run)

    return parser


def cmd_list_confs(_args: argparse.Namespace, config: AppConfig) -> None:
    if Table is None:
        print("Key\tName\tFetcher\tEnricher")
        for conf in sorted(config.conferences.values(), key=lambda item: item.key):
            print(f"{conf.key}\t{conf.name}\t{conf.fetcher}\t{conf.enrich_with or ''}")
        return

    table = Table(title="Supported Conferences")
    table.add_column("Key")
    table.add_column("Name")
    table.add_column("Fetcher")
    table.add_column("Enricher")
    for conf in sorted(config.conferences.values(), key=lambda item: item.key):
        table.add_row(conf.key, conf.name, conf.fetcher, conf.enrich_with or "")
    console.print(table)


def cmd_models(_args: argparse.Namespace, _config: AppConfig) -> None:
    from .providers.openai_compat import list_openai_models, openai_base_url

    console.print(f"OpenAI-compatible base URL: {openai_base_url()}")
    for model in list_openai_models():
        print(model)


def cmd_fetch(args: argparse.Namespace, config: AppConfig) -> None:
    from .cache import PaperCache

    conf_keys = _parse_conf_keys(args.conf)
    with PaperCache(config.sqlite_path) as cache:
        for conf_key in conf_keys:
            conf = _get_conf(config, conf_key)
            inserted, total = fetch_conference(config, cache, conf)
            console.print(f"[green]{conf.key}[/green]: inserted {inserted}, cached total {total}")


def cmd_filter(args: argparse.Namespace, config: AppConfig) -> None:
    from .cache import PaperCache

    conf = _get_conf(config, args.conf)
    with PaperCache(config.sqlite_path) as cache:
        ranked, total = rank_cached(config, cache, conf, args.topic, args.top_k)
    payload = {
        "conf": conf.key,
        "topic": args.topic,
        "total_papers": total,
        "top_k": len(ranked),
        "papers": [_ranked_to_json(item) for item in ranked],
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
        console.print(f"Wrote {args.output}")
    else:
        console.print(text)


def cmd_summarize(args: argparse.Namespace, config: AppConfig) -> None:
    from .cache import PaperCache

    conf = _get_conf(config, args.conf)
    with PaperCache(config.sqlite_path) as cache:
        path = summarize_cached(config, cache, conf, args.topic, args.top_k)
    console.print(f"[green]Wrote report:[/green] {path}")


def cmd_run(args: argparse.Namespace, config: AppConfig) -> None:
    from .cache import PaperCache

    conf = _get_conf(config, args.conf)
    with PaperCache(config.sqlite_path) as cache:
        inserted, total = fetch_conference(config, cache, conf)
        console.print(f"[green]{conf.key}[/green]: inserted {inserted}, cached total {total}")
        path = summarize_cached(config, cache, conf, args.topic, args.top_k)
    console.print(f"[green]Wrote report:[/green] {path}")


def fetch_conference(config: AppConfig, cache: PaperCache, conf: Conference) -> tuple[int, int]:
    from .fetchers import create_enricher, create_fetcher

    fetcher = create_fetcher(conf.fetcher)
    console.print(f"Fetching {conf.name} via {conf.fetcher}...")
    papers = list(fetcher.fetch(conf))
    if conf.enrich_with:
        console.print(f"Enriching {len(papers)} papers via {conf.enrich_with}...")
        enricher = create_enricher(conf.enrich_with)
        papers = enricher.enrich(papers)
    inserted = cache.add_papers(papers)
    return inserted, cache.count_papers(conf.key)


def rank_cached(
    config: AppConfig,
    cache: PaperCache,
    conf: Conference,
    topic: str,
    top_k: int,
) -> tuple[list[RankedPaper], int]:
    from .pipeline.filter import rank_papers
    from .providers import create_embedding_client

    embedding = create_embedding_client(config.settings)
    batch_size = int(config.settings.get("embedding", {}).get("batch_size", 64))
    ranked, total = rank_papers(
        cache=cache,
        conf=conf.key,
        topic=topic,
        embedding_client=embedding,
        top_k=top_k,
        batch_size=batch_size,
    )
    if not ranked:
        console.print(f"[yellow]No papers found for {conf.key}. Run fetch first.[/yellow]")
    return ranked, total


def summarize_cached(
    config: AppConfig,
    cache: PaperCache,
    conf: Conference,
    topic: str,
    top_k: int,
) -> Path:
    from .pipeline.report import write_report
    from .pipeline.summarize import summarize_ranked_papers
    from .providers import create_llm_client

    ranked, total = rank_cached(config, cache, conf, topic, top_k)
    if not ranked:
        raise SystemExit(1)
    llm = create_llm_client(config.settings)
    llm_cfg = config.settings.get("llm", {})
    summaries = summarize_ranked_papers(
        ranked,
        topic=topic,
        llm_client=llm,
        max_tokens=int(llm_cfg.get("max_tokens", 900)),
        concurrency=int(llm_cfg.get("concurrency", 8)),
    )
    return write_report(
        output_dir=config.output_dir,
        conf=conf,
        topic=topic,
        total_papers=total,
        summaries=summaries,
    )


def _ranked_to_json(item: RankedPaper) -> dict:
    paper = item.paper
    return {
        "score": item.score,
        "uid": paper.uid,
        "title": paper.title,
        "authors": paper.authors,
        "abstract": paper.abstract,
        "pdf_url": paper.pdf_url,
        "source_url": paper.source_url,
        "source": paper.source,
        "year": paper.year,
    }


def _parse_conf_keys(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _get_conf(config: AppConfig, key: str) -> Conference:
    try:
        return config.conferences[key]
    except KeyError as exc:
        known = ", ".join(sorted(config.conferences))
        raise SystemExit(f"Unknown conference '{key}'. Known conferences: {known}") from exc


def _strip_rich_markup(value: str) -> str:
    return (
        value.replace("[green]", "")
        .replace("[/green]", "")
        .replace("[yellow]", "")
        .replace("[/yellow]", "")
    )
