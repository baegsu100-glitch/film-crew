# Film Crew

One agent skill that splits AI video production into the jobs of a film crew: producer, writer, director, production designer, prompt writer, VFX, sound, lyricist, music video director, editor, reviewer, diagnostician and publisher.

The skill documents are written in Korean. Agents that read Korean can use them while working in another language.

[한국어](README.md)

## Install

For Claude Code, copy the skill folder into your personal skills folder:

```bash
mkdir -p ~/.claude/skills && cp -R skills/film-crew ~/.claude/skills/
```

Other agents that support the `SKILL.md` format can load the same folder.

## What you get

- [`SKILL.md`](skills/film-crew/SKILL.md) sends the agent to the role it needs, so it does not load everything at once.
- [Role guides](skills/film-crew/roles) cover story, shots, reference images, prompts, sound, editing and review.
- [Notes on seven video models](skills/film-crew/references/video-models.md) and [five image models](skills/film-crew/references/image-models.md), dated and labeled by evidence.
- [A failure list](skills/film-crew/references/failures.md) organized by symptom.
- Two scripts: `check_shots.py` finds gaps and contradictions in a shot list, and `media_check.py` finds technical faults in a finished file.

## Limits

It does not generate media or connect to paid services. No controlled comparison has measured how much it improves results. Most model notes come from one or two productions between September and December 2026, so check the current official documentation.

Released under the [MIT License](LICENSE). Sources are listed in [CREDITS.md](CREDITS.md).
