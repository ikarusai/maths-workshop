# Using the skill packages

Checked against the official host documentation on 12 December 2026. Each ZIP has one `maths-workshop/` root, one `SKILL.md` with a name and description, a Python 3.9+ helper, an original example collection, diagram and teaching references.

**Claude.** Anthropic documents a ZIP of the named skill folder. Code execution and file creation must be enabled. Its guidance covers individual Free, Pro, Max and Ultra accounts and Team or Enterprise workspaces subject to organisation controls. Use **Plugins → Add → Upload plugin**, or the skill upload option under **Customize → Skills** in that interface. From the extracted directory, `python3 scripts/tutor.py demo` exercises the bundled checker. [Claude packaging](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) · [Claude eligibility and uploads](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

**ChatGPT.** OpenAI identifies eligible Business, Enterprise, Healthcare and Edu workspaces. Upload access depends on workspace permissions and availability. Use **Plugins → Skills → Add → Upload from your computer** where available. The ChatGPT article describes the upload flow. The developer guide documents the skill folder and required metadata. The provided ZIP follows this folder structure. [ChatGPT eligibility and upload guidance](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [OpenAI skill layout](https://developers.openai.com/plugins/build/skills)

From the extracted ChatGPT directory:

```sh
python3 scripts/tutor.py --state practice.sqlite3 <<'JSON'
{"action":"practice","args":{"unit":"WMA11","topic":"trigonometry"}}
JSON
```

Both packages run without installing third-party Python libraries. If browsing is missing, cite only what can be established and indicate the date of catalogue checks. If execution or persistence is missing, run the CLI on your computer. [Personal-account prompt and local workflow](personal.md)

Package checks validate the manifests, compare the archives against their sources and run the actual extracted helpers across multiple processes. Installation, activation, model invocation and cross-chat storage in the official Claude and ChatGPT products have not been exercised.
