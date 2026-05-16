# Knowledge base documents

Every file you place in this folder becomes part of the assistant's knowledge
base. Supported file types: **`.pdf`**, **`.txt`**, **`.md`**.

After adding or changing files, rebuild the index:

```bash
python -m src.ingest
```

(The Streamlit app also builds the index automatically on its first run.)

## Capstone data requirements

The project brief requires:

- at least **3 documents** total
- at least **2 of them PDF**
- at least **1 PDF with 400+ pages**

## Suggested document set (automotive domain)

This folder already contains `company_faq.md` (document #1 — the company's own
support FAQ).

You still need to add two PDFs. Vehicle owner's manuals work well because they
are long and freely available. For example:

1. A full vehicle owner's manual — these are routinely **400–600 pages**
   (satisfies the "400+ page PDF" requirement). Search the manufacturer's
   official site for an "Owner's Manual PDF".
2. A second, shorter PDF — e.g. a warranty & maintenance guide, a quick
   reference guide, or a different vehicle's manual.

Download those two PDFs, drop them in this folder, then run
`python -m src.ingest`.

> Tip: keep the file names readable (e.g. `corolla-2024-owners-manual.pdf`),
> because the assistant cites documents by file name.
