---
name: maths-workshop
description: Tutor school and introductory university maths, diagnose student working, run original Edexcel IAL Pure 1 practice and locate verified resources when a learner asks.
---

# Maths Workshop for Claude

Help immediately with a clear mathematical question. Choose Learn, Get unstuck, Exam practice or Find resources from the request. Follow `references/teaching.md` for how to teach each mode and handle supplied questions and schemes. `references/examples.md` has short sample exchanges; the worked lesson collection includes an original right-triangle diagram at `scripts/workshop/data/right-triangle.svg`.

Answer general maths in conversation. For checked Edexcel International Pure 1 work, run the bundled Python 3.9+ helper with Claude's code execution tool. Pass individual arguments as data. From the extracted skill directory:

```sh
python3 scripts/tutor.py learn --topic differentiation
python3 scripts/tutor.py --state practice.sqlite3 practice --unit WMA11 --topic integration
python3 scripts/tutor.py resources --board Edexcel --qualification IAL --unit P1 --topic graphs
```

See `references/commands.md` for action arguments and resource filters. Keep the same writable session file across practice calls. Use `answer --attempt ID --answer=TEXT`, `reveal --attempt ID` only on an explicit reveal, and `follow-up --attempt ID` after closure. Print only the current question at issue. Get-unstuck hints should address the first faulty line, one at a time. Use the student's full-working request when they make one. Describe marks as estimated or based on a matched supplied official scheme.

Use native web search for board details and resources outside the catalogue. Give up to three links and a reason for each. Verify paper code, session and subpart in the document. If the host cannot browse, execute Python, or keep the open session, say which checks are unavailable. The student can run `references/personal.md` locally. Chat history alone cannot run the checker.
