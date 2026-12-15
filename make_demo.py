#!/usr/bin/env python3
"""Render demo.mp4 from real run output (slides, no face)."""
import subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
brief = (ROOT / "brief.md").read_text() if (ROOT / "brief.md").exists() else ""
slides = [
    ("TriageMinion", "OpenMinion issue-triage agent\nCortensor Hackathon #5 (DoraHacks)\n\nOne repeatable workflow:\nJSON issues -> prioritized triage brief"),
    ("OpenMinion SDK workflow", "from openminion import Agent, tool\n\n@tool(min_scope='READ_ONLY', idempotent=True)\ndef classify_issue_tool(title, body='') -> str: ...\n\nwith Agent(tools=[classify, estimate, owner],\n           session_id='triage-demo') as agent:\n    result = agent.run(prompt)"),
    ("Run (offline reproduction)", "$ python app.py --mode offline \\\n    --input sample_issues.json --output brief.md\n\nSame tool functions, no model call,\nlabelled offline in the output.\nAgent mode: openminion setup --no-chat\nthen --mode agent (provider required)."),
    ("Result: brief.md", "\n".join(brief.splitlines()[:16])),
    ("Tests + building blocks", "$ python -m pytest -q  # test_app.py\n4 tests: classify / effort / owner / sorting\n\nTested: @tool + READ_ONLY permissions,\nexplicit sessions, Agent lifecycle,\nProviderError / TurnTimeoutError.\nSee BUILDING_BLOCKS_TESTED.md"),
    ("What we learned", "Tools first, prompt second.\nApproval metadata is a feature.\nHonest modes: echo vs offline vs model.\nNext: Cortensor Portal / Gemma4 run\n+ label-applying write tool behind approval."),
]
font_paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
title_f = ImageFont.truetype(font_paths[0], 54)
body_f = ImageFont.truetype(font_paths[2], 30)
frames = ROOT / "frames"; frames.mkdir(exist_ok=True)
for i, (t, b) in enumerate(slides):
    img = Image.new("RGB", (1280, 720), (13, 17, 23))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 110], fill=(22, 27, 34))
    d.text((60, 28), t, font=title_f, fill=(88, 166, 255))
    y = 150
    for line in b.splitlines():
        for w in textwrap.wrap(line, 72) or [""]:
            d.text((60, y), w, font=body_f, fill=(230, 237, 243)); y += 42
    img.save(frames / f"{i:02d}.png")
# 12.5s per slide x 6 = 75s
subprocess.run(["ffmpeg", "-y", "-framerate", "1/12.5", "-i", str(frames / "%02d.png"),
                "-c:v", "libx264", "-r", "30", "-pix_fmt", "yuv420p",
                str(ROOT / "demo.mp4")], check=True, capture_output=True)
print("demo.mp4 written")
