## Contributing

Additions and corrections are welcome. Please edit [`data/papers.yaml`](data/papers.yaml) rather than [`README.md`](README.md), then run:

```bash
pip install -e ".[dev]"
python3 scripts/verify.py          # checks the entry against arXiv, or OpenAlex by DOI or title
python3 scripts/build_readme.py    # regenerates README.md
python3 scripts/export_bib.py      # regenerates rsi-ai4ai.bib (BibTeX for every entry)
python3 scripts/audit.py           # verifies cross-file integrity across data/ and rsi-ai4ai.bib
make check                         # runs the full test and validation suite
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the entry schema and tagging guide.

## Maintainer

- **Name:** Yug Patel
- **Email:** [yug.dev04@gmail.com](mailto:yug.dev04@gmail.com)
- **GitHub:** [@Yug-dev0](https://github.com/Yug-dev0)

## Citation

If this list helps your work, please cite the accompanying survey (BibTeX will be added with the preprint).

## License

[CC0 1.0](LICENSE). To the extent possible under law, Yug Patel ([yug.dev04@gmail.com](mailto:yug.dev04@gmail.com)) has waived all copyright and related rights to this list.
