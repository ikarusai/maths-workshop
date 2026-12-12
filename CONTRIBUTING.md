# Contributing original topics and packs

1. Identify the board, qualification, unit and specification version. Cite the official unit statement. If the curriculum cannot be verified, contribute a general lesson and label its coverage accordingly.
2. Add a stable topic ID and aliases in `workshop/data/topics.json`. A lesson has an idea, an original question, ordered steps with reasons and one hint each, a common mistake and a transfer question. For a new diagram, supply descriptive labels and a text alternative.
3. For the existing pack, add an authored item to `workshop/data/p1.json` or an original parameter family in `workshop/templates.py`. Keep IDs unique. Supply a template identity, syllabus reference, learner-facing question, checker specification and annotated working. Choose a different mathematical task for an independent follow-up when possible. Do not reuse live items for public walkthroughs.
4. Write exact expected answers and a verification method. Manually solve each new item. Exercise plausible mistakes, equivalent values, forbidden inputs and unsupported notation through the actual checker. Avoid widening the grammar when correctness would depend on an unverified domain or a proof.
5. Add a realistic student prompt and expected behaviour to `fixtures/tutoring.json` or a focused test. Test the transport and solution gate if behaviour changes. Add a separate loader and explicit syllabus routing before advertising any additional checked pack.
6. Keep resources as metadata links. For a new exact paper locator, inspect both the cover and the numbered part, then record the series, code, PDF page and digest. Check question papers and mark schemes independently. Never commit publisher PDFs, student files, credentials or machine-specific paths.

Run the verification commands in the README, stage intended source files for the clean-install test, and rebuild both distributable packages after changing shared code, data or skill instructions.
