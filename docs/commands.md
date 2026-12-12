# Helper actions

The ChatGPT adapter accepts `{"action":"learn","args":{"topic":"probability"}}` on standard input. The Claude adapter and CLI take the same argument names as flags, changing underscores to hyphens. Place `--state FILE` before the action to select a particular student's session.

| Action | Required arguments | Optional arguments |
| --- | --- | --- |
| `map` or `route` | None | `board`, `qualification`, `unit` |
| `learn` | `topic` | `board`, `qualification`, `unit` |
| `unstuck` | `topic` | `steps` as an ordered list of checkpoint answers, `full` as a boolean. In the terminal repeat `--step`. |
| `practice` | `topic` | `board`, `qualification`, `unit`. With no syllabus arguments the local command explicitly selects the bundled WMA11 practice pack. |
| `answer` | `attempt`, `answer` | None |
| `solution`, `reveal`, `follow-up` | `attempt` | None |
| `resources` | None | `board`, `qualification`, `unit`, `topic`, `year` as an integer, `session`, `paper_code`, `question`, `kind`, `live` as a boolean |
| `demo` | None | None |

Resource kinds are `specification`, `index`, `notes`, `worked`, `paper` and `scheme`. Common names such as “question paper” and “mark scheme” also work. Use the exact full paper code and session when the learner requests a particular question. A year-only search returns labelled candidates.

```json
{"action":"resources","args":{"board":"Edexcel","qualification":"IAL","unit":"P1","year":2024,"session":"June","paper_code":"WMA11/01","question":"7(a)(ii)","kind":"mark scheme","live":true}}
```

For an expression with an excluded input, use `expression | x!=a` or `expression for x ≠ a`. For multiple exclusions, write `expression | x!=a, x!=b`. When checking a worked lesson, send the student's lines in the named checkpoint order. A different method needs conversational review.
