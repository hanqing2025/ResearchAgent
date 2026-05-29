# Research Agent

Research Agent is a CLI tool for fetching top-conference paper metadata, ranking papers against a user topic with embeddings, and generating Chinese Markdown summaries with an LLM.

## Install

```bash
cd /home/hanqingzhang/AgentWork/researchAgent
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Fill `.env` with the provider keys you plan to use:

```bash
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
SEMANTIC_SCHOLAR_API_KEY=
VOYAGE_API_KEY=
```

The default `config/settings.yaml` uses OpenAI for both embeddings and LLM generation. You can switch `llm.provider` to `anthropic` or `embedding.provider` to `voyage`.

## Usage

List supported conferences:

```bash
python3 -m research_agent list-confs
```

Fetch metadata into SQLite:

```bash
python3 -m research_agent fetch --conf neurips-2024
python3 -m research_agent fetch --conf ndss-2024
```

Rank cached papers without LLM summarization:

```bash
python3 -m research_agent filter --conf ndss-2024 --topic "fuzzing for kernel bugs" --top-k 10
```

Generate a Chinese Markdown report:

```bash
python3 -m research_agent summarize --conf ndss-2024 --topic "fuzzing for kernel bugs" --top-k 5
```

Run fetch and summarize together:

```bash
python3 -m research_agent run --conf neurips-2024 --topic "agentic LLM evaluation" --top-k 10
```

Reports are written to `output/`. The SQLite database and cached embeddings are stored in `cache/papers.db`.

## Data Sources

- `openreview`: NeurIPS, ICLR, and ICML where available.
- `acl_anthology`: ACL, EMNLP, and NAACL via the anthology BibTeX dump.
- `dblp`: generic venue listings for security and software engineering venues.
- `semantic_scholar`: optional enrichment for abstracts and open-access PDF links.
- `usenix`: USENIX Security technical sessions.

## Notes

- The MVP only uses titles, authors, abstracts, source links, and PDF URLs. It does not download or parse PDF full text.
- `fetch` can run without LLM or embedding keys unless the conference uses Semantic Scholar enrichment and you want higher rate limits.
- `filter`, `summarize`, and `run` require a configured embedding provider key.
- `summarize` and `run` require a configured LLM provider key.


===
在项目目录执行：

  cd /home/hanqingzhang/AgentWork/researchAgent

  先装依赖：

  python3 -m venv .venv
  source .venv/bin/activate
  pip install -e .

  然后先跑一个不需要外部 LLM 的命令：

  python3 -m research_agent list-confs

  再试抓论文，比如 OpenReview 源：

  python3 -m research_agent fetch --conf neurips-2024

  抓完后试筛选：

  python3 -m research_agent filter --conf neurips-2024 --topic "LLM agents and tool use" --top-k 10

  最后试总结，会调用你的 5.5 接口：

  python3 -m research_agent summarize --conf neurips-2024 --topic "LLM agents and tool use" --top-k 5

  生成报告会在：

  output/

  如果想一键抓取并总结：

  python3 -m research_agent run --conf neurips-2024 --topic "LLM agents and tool use" --top-k 5