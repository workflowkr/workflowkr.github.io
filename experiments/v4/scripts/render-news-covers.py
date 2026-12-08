"""Make review covers for the newest candidate in each news category."""

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from textwrap import wrap


CATEGORIES = {
    "data": ("DATA", "#65e2cc", "#103941"),
    "tool": ("TOOL RELEASE", "#c8a8ff", "#302151"),
    "paper": ("RESEARCH", "#ffadca", "#492339"),
}


def render_cover(item, fingerprint):
    label, accent, background = CATEGORIES[item["category"]]
    lines = wrap(item["title"], width=32, max_lines=4, placeholder="…")
    title = "\n".join(
        f'<tspan x="76" y="{216 + index * 64}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    )
    source = escape(f'{item["source"]}  ·  {item["published_on"]}')
    angle = int(fingerprint[:2], 16) - 128
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630" role="img" aria-label="{escape(item['title'])}">
  <defs>
    <linearGradient id="background" x2="100%" y2="85%">
      <stop stop-color="#091426"/>
      <stop offset="1" stop-color="{background}"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#background)"/>
  <g transform="rotate({angle} 1010 318)" fill="none" stroke="{accent}">
    <circle cx="1010" cy="318" r="227" opacity=".17"/>
    <circle cx="1010" cy="318" r="175" stroke-width="22" stroke-dasharray="730 370" opacity=".28"/>
    <circle cx="1010" cy="318" r="128" opacity=".32"/>
    <path d="M1010 93h106l66 64M882 318H820l-52 52M1010 495v54l76 60" opacity=".5" stroke-width="2"/>
    <circle cx="1010" cy="93" r="8" fill="{accent}"/>
    <circle cx="882" cy="318" r="6" fill="{accent}"/>
  </g>
  <g font-family="system-ui, sans-serif">
    <text x="76" y="86" fill="{accent}" font-size="22" font-weight="650" letter-spacing="4">WORKFLOWKR  /  {label}</text>
    <text fill="#f4f7fd" font-size="49" font-weight="700">{title}</text>
    <path d="M76 509H1124" stroke="{accent}" stroke-opacity=".42"/>
    <text x="76" y="562" fill="#dce7f7" font-size="24">{source}</text>
  </g>
</svg>
'''


def write_covers(items, destination):
    destination.mkdir(parents=True, exist_ok=True)
    covers = {}
    for item in sorted(items, key=lambda candidate: candidate["published_on"], reverse=True):
        category = item["category"]
        if category not in CATEGORIES or category in covers:
            continue
        fingerprint = sha256(item["url"].encode()).hexdigest()[:12]
        filename = f"{category}-{fingerprint}.svg"
        (destination / filename).write_text(render_cover(item, fingerprint), encoding="utf-8")
        covers[category] = {**item, "cover": filename}

    (destination / "manifest.json").write_text(
        json.dumps(list(covers.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return len(covers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidates", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    data = json.loads(args.candidates.read_text(encoding="utf-8"))
    count = write_covers(data["items"], args.destination)
    print(f"Generated {count} review covers.")


if __name__ == "__main__":
    main()
