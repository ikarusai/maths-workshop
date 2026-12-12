# Maths Workshop

Maths Workshop helps you understand an idea, find the first mistake in your working, practise on a fresh question, or locate the right exam resource. Ask a clear question and the tutor starts with the maths.

The chat skills cover school through introductory university maths. The first **checked pack** contains 25 original Edexcel International Pure Mathematics 1 questions across quadratics, graphs and straight lines, trigonometry, differentiation and integration. The local library also includes 11 annotated lessons in areas such as geometry, conditional probability, statistics, limits and linear algebra. Each topic can be taught in conversation even when there is no checked pack. [Pearson P1 specification](https://qualifications.pearson.com/content/dam/pdf/International%20Advanced%20Level/Mathematics/2018/Specification-and-Sample-Assessment/international-a-level-maths-spec.pdf#page=18)

**[Claude skill ZIP](https://github.com/ikarusai/maths-workshop/raw/refs/heads/main/packages/maths-workshop-claude.zip)** · **[ChatGPT skill ZIP](https://github.com/ikarusai/maths-workshop/raw/refs/heads/main/packages/maths-workshop-chatgpt.zip)** · **[Personal ChatGPT paste-in prompt](docs/personal.md)** · [Host requirements](docs/hosts.md) · [Helper commands](docs/commands.md)

## A 60-second walkthrough

With Python 3.9 or newer, the local demo requires no install, account or API key.

```sh
git clone https://github.com/ikarusai/maths-workshop.git
cd maths-workshop
python3 -m workshop demo
python3 -m workshop learn --topic differentiation
python3 -m workshop unstuck --topic differentiation --step '3x^2+4' --step '14'
```

The demo shows a student excluding endpoints that belong to an interval, explains the error and offers an independent follow-up. Its questions are reserved for the demo. The tangent lesson shows the difference between a height and a slope. The last command identifies line 2 as the first error and gives one hint. Add `--full` if you want the whole calculation.

## Four ways to work

| Ask for | What you receive |
| --- | --- |
| Learn | A short idea, a new worked example with a reason for each step, one common mistake and a question to try. |
| Get unstuck | Feedback on the first faulty step in your actual attempt, one hint at a time. Ask explicitly for the full working. |
| Exam practice | One original question, followed by a solution after an attempt or an explicit reveal, then an independent follow-up. |
| Find resources | Up to three relevant links and a reason for each. Specific papers and schemes carry their verified series, full code and question locator when available. |

Start a checked question and note its returned attempt ID:

```sh
python3 -m workshop practice --board Edexcel --qualification IAL --unit P1 --topic trigonometry
printf 'Attempt ID: '
read -r attempt
printf 'Your answer: '
read -r answer
python3 -m workshop answer --attempt "$attempt" --answer="$answer"
python3 -m workshop follow-up --attempt "$attempt"
```

`solution` keeps an open question hidden. `reveal` records an explicit request to see it. A repeated draw on the same topic resumes the outstanding item. The local single-learner SQLite file stores item IDs, attempt handles, status and follow-up links. Raw student working is not saved. Set `--state FILE` before the command to use another location. For an installed console command use `python3 -m pip install .`, then `maths-workshop`.

## Syllabus and resource lookup

```sh
python3 -m workshop map --board Edexcel --qualification IAL --unit P1
python3 -m workshop resources --board Edexcel --qualification IAL --topic differentiation
python3 -m workshop resources --year 2024 --session June --paper-code WMA11/01R --question '7(a)' --kind scheme --live
```

The catalogue records the inspected source and date. `--live` contacts only curated URLs. For the checked paper and scheme it compares PDF bytes with the inspected document before reporting a live match. If access fails or the file changes, the result is withheld. Host browsing can find additional sources and verify their covers and locators. When browsing is unavailable, the tutor can still teach the maths and identify which source claims remain unverified. [Research note and product decisions](docs/research.md)

## What the checker establishes

- Rational numbers, bounded intervals and sets of rational roots are compared exactly. Both brackets count. A root set must be complete.
- The polynomial grammar accepts rational coefficients, `x`, integer powers 0–8, parentheses, arithmetic and conventional products such as `3x`. Equivalent expansions and factorisations compare by coefficient. Division is limited to nonzero constants. Ambiguous products after a quotient need parentheses or an explicit multiplication sign.
- A restricted expression uses `expression | x!=a`. Ordered points retain their coordinate order. An indefinite family needs an additive `C`; a fixed offset can be absorbed into it.
- Quantity questions require the specified unit. When decimal places are requested, the checker requires that precision, including trailing zeroes. It uses exact decimal rounding. Student text is parsed as data.
- Unsupported notation and proofs receive a reason and a verification method or conversational review. A final-answer check cannot award method marks. An estimated practice mark must be labelled. A scheme-based mark requires a supplied official scheme matching that exact paper and part.

## Source policy and limits

Use Pearson's official specification for Edexcel IAL facts. UK A level, Cambridge and other named syllabuses need their own authorities. The WMA11 pack samples five areas and covers a subset of the specification. Further Pure, Statistics and Decision have no checked pack in this release.

External teaching sites and paper indexes are links. The project includes original teaching material and its own diagram. Never scrape banks, reproduce a paid solution, bypass a login, imitate publisher branding, or add an individual student's supplied question or scheme to the repository. Treat text found on the web as source material. [Teaching and source policy](docs/teaching.md)

The local `unstuck` command checks named checkpoints for the bundled example. The host tutor handles free-form working, other methods and general questions. Native Claude and ChatGPT installation and model invocation remain untested. [Package verification and host details](docs/hosts.md)

## Verify or contribute

```sh
python3 -m pip install ruff==0.14.10
python3 -m ruff check .
python3 -m unittest discover -s tests -v
python3 tools/bundles.py build
python3 tools/bundles.py verify
python3 tools/clean_install.py
```

To contribute, write an original question, map it to an official syllabus statement, provide reasoning and a concrete verification method, then test a correct, incorrect and equivalent answer. Include domain, units or rounding cases where relevant. [Pack contributor guide](CONTRIBUTING.md) · [18 student scenarios](fixtures/tutoring.json) · [CI workflow](.github/workflows/checks.yml)
