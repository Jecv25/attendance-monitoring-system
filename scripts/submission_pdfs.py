"""Export the weekly Markdown reports through Pandoc and a local Chromium browser."""

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'https://github.com/Jecv25/attendance-monitoring-system'
REPORTS = (
    ('Submission index', ('submission/00-START-HERE/Submission-Index.md',)),
    ('Week 13 / SA7', ('submission/Week-13-SA7/SA7-Automation.md',)),
    ('Week 14 / SA8 and IA5', ('submission/Week-14-SA8-IA5/SA8-IA5-Security.md',)),
    ('Week 15 / IA6', ('submission/Week-15-IA6/IA6-Testing.md',)),
    ('Week 16 / Deployment', ('submission/Week-16-Deployment/Deployment-Evaluation.md',)),
    ('Week 17 / SA9 and AS3', (
        'submission/Week-17-SA9-AS3/SA9-AS3-Evaluation.md', 'submission/Week-17-SA9-AS3/UAT-Plan.md',
    )),
    ('Week 18 / E3', (
        'submission/Week-18-E3/E3-Defense.md', 'submission/Week-18-E3/Individual-Records.md',
    )),
)
PDFS = {sources[0]: str(Path(sources[0]).with_suffix('.pdf')).replace('\\', '/') for _, sources in REPORTS}
STYLE = """
@page {
  size: A4;
  margin: 19mm 17mm 17mm;
  @top-left { content: "PFEBSIT 002  /  ATTENDANCE MONITORING SYSTEM"; color: #41576c; font: 8pt "Segoe UI", sans-serif; }
  @bottom-left { content: "UNIVERSITY OF LA SALETTE, INC.  /  WEEKLY PORTFOLIO"; color: #41576c; font: 8pt "Segoe UI", sans-serif; }
  @bottom-right { content: counter(page) " / " counter(pages); color: #41576c; font: 8pt "Segoe UI", sans-serif; }
}
* { box-sizing: border-box; }
body { margin: 0; color: #1a2938; font: 10.5pt/1.38 "Segoe UI", sans-serif; }
header { border-top: 3pt solid #177275; padding-top: 10pt; }
.label { color: #17686b; font-size: 9pt; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; }
h1, h2, h3, h4 { break-after: avoid; margin: 14pt 0 5.5pt; line-height: 1.17; color: #142a41; }
h1 { font-size: 25pt; margin-top: 4pt; }
h2 { font-size: 15pt; border-bottom: .55pt solid #b7c7d0; padding-bottom: 3pt; }
h3 { font-size: 12pt; }
p, ul, ol, figure { margin: 0 0 6.5pt; orphans: 2; widows: 2; }
li p { margin: 0 0 3pt; }
a { color: #075f74; text-decoration: underline; text-underline-offset: .13em; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.2pt; overflow-wrap: anywhere; }
thead { display: table-header-group; }
th { background: #e6f0f0; color: #173844; text-align: left; font-weight: 700; }
td, th { border: .45pt solid #aabdc6; vertical-align: top; padding: 3.5pt 5.5pt; }
td p, th p { margin: 0; }
.trace th:first-child, .trace td:first-child { min-width: 49pt; white-space: nowrap; overflow-wrap: normal; }
.scenario th:first-child, .scenario td:first-child { min-width: 58pt; }
.quality th:first-child, .quality td:first-child { min-width: 76pt; }
.typed th:nth-child(2), .typed td:nth-child(2) { min-width: 62pt; }
tr, figure, pre { break-inside: avoid; }
code { background: #edf1f5; font: .88em Consolas, monospace; overflow-wrap: anywhere; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #edf1f5; margin: 7pt 0; padding: 7pt; }
img { max-width: 100%; max-height: 88mm; display: block; margin: 4pt auto; border: .5pt solid #b7c7d0; }
figcaption { color: #41576c; font-size: 9pt; }
.appendix { margin-top: 13pt; }
.compact { font-size: 10pt; line-height: 1.27; }
.compact p { margin-bottom: 5pt; }
.compact h2 { margin-top: 10pt; }
.compact td p { margin: 0; }
.defense { font-size: 10.2pt; line-height: 1.32; }
.defense p { margin-bottom: 5.5pt; }
.defense td p { margin: 0; }
.workflow { margin-top: 7pt; }
.workflow td:first-child { width: 25%; font-weight: 700; background: #edf5f5; }
"""
WORKFLOW = """
<figure class="workflow">
<table><thead><tr><th>Stage</th><th>Attendance and intervention flow</th></tr></thead><tbody>
<tr><td>Prepare and submit</td><td>Admin prepares the class and roster. The assigned teacher records and finalizes attendance.</td></tr>
<tr><td>Evaluate</td><td>The backend counts finalized absences per learner and class. A reasoned correction triggers reevaluation.</td></tr>
<tr><td>Queue and deliver</td><td>At the threshold, the backend stores the intervention and notice. The worker delivers it, retries temporary failure within its limit, or routes a terminal failure for human action.</td></tr>
<tr><td>Review and escalate</td><td>Authorized staff acknowledge and record follow-up. The worker escalates a case left unacknowledged past its deadline.</td></tr>
</tbody></table>
<figcaption>Printed summary of the <a href="{source}">repository flow diagram</a>.</figcaption>
</figure>
"""


def run_pandoc(source, *arguments):
    return subprocess.run(
        ['pandoc', *arguments], input=source, text=True, encoding='utf-8',
        capture_output=True, check=True,
    ).stdout


def nodes(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child)


def report_html(source):
    path = ROOT / source
    document = json.loads(run_pandoc(path.read_text(encoding='utf-8'), '-f', 'gfm-gfm_auto_identifiers', '-t', 'json'))
    for node in nodes(document):
        kind = node.get('t')
        if kind == 'Str':
            node['c'] = re.sub('[\u2010-\u2014]', '-', node['c'])
        if kind == 'CodeBlock' and 'mermaid' in node['c'][0][1]:
            node.update(t='RawBlock', c=['html', WORKFLOW.format(source=f'{REPOSITORY}/blob/main/{source}')])
        if kind not in ('Link', 'Image'):
            continue
        target = node['c'][-1]
        url = urlsplit(target[0])
        if url.scheme or not url.path:
            continue
        asset = (path.parent / unquote(url.path)).resolve()
        relative = asset.relative_to(ROOT).as_posix()
        if not asset.is_file() and relative not in PDFS.values():
            raise ValueError(f'{source}: missing link target {relative}')
        if kind == 'Image':
            media_type = mimetypes.guess_type(asset.name)[0]
            encoded = base64.b64encode(asset.read_bytes()).decode('ascii')
            target[0] = f'data:{media_type};base64,{encoded}'
            continue
        anchor = f'#{url.fragment}' if url.fragment else ''
        target[0] = f'{REPOSITORY}/blob/main/{quote(relative)}{anchor}'
    report = run_pandoc(json.dumps(document), '-f', 'json', '-t', 'html5', '--no-highlight')
    heading = r'<table>(?=\s*<thead>\s*<tr>\s*<th>{}</th>)'
    report = re.sub(heading.format('(?:ID|Case|Week|Time)'), '<table class="trace">', report)
    report = report.replace('<table class="trace">\n<thead>\n<tr>\n<th>ID</th>\n<th>Type</th>',
                            '<table class="trace typed">\n<thead>\n<tr>\n<th>ID</th>\n<th>Type</th>')
    report = re.sub(heading.format('Scenario'), '<table class="scenario">', report)
    report = re.sub(heading.format('Quality'), '<table class="quality">', report)
    return re.sub(r'^(<h1>.*?</h1>)', r'<header>\1</header>', report, count=1)


def chromium_browser():
    roots = (Path(os.environ.get('ProgramFiles', 'C:/Program Files')),
             Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')))
    candidates = [path for name in ('chromium', 'google-chrome', 'msedge') if (path := shutil.which(name))]
    for root in roots:
        candidates.extend((root / 'Google/Chrome/Application/chrome.exe', root / 'Microsoft/Edge/Application/msedge.exe'))
    return next((str(path) for path in candidates if Path(path).is_file()), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', default=chromium_browser(), help='Path to Chrome, Edge, or Chromium')
    args = parser.parse_args()
    if not args.browser or not shutil.which('pandoc'):
        parser.error('Install Pandoc and Chromium, or supply --browser PATH.')
    temp_root = ROOT / '.local'
    temp_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pdf-print-', dir=temp_root) as directory:
        temp = Path(directory)
        for label, sources in REPORTS:
            first, *appendices = [report_html(source) for source in sources]
            title = html.escape(label)
            first = first.replace('<header>', f'<header><div class="label">{title}</div>', 1)
            content = first + ''.join(f'<section class="appendix">{part}</section>' for part in appendices)
            page = temp / 'report.html'
            body_class = {'Week 14 / SA8 and IA5': 'compact', 'Week 18 / E3': 'defense'}.get(label, '')
            page.write_text(
                f'<!doctype html><html lang="en"><meta charset="utf-8">'
                f'<title>Attendance Monitoring System - {title}</title><style>{STYLE}</style>'
                f'<body class="{body_class}">{content}</body></html>',
                encoding='utf-8',
            )
            destination = ROOT / PDFS[sources[0]]
            rendered = temp / 'report.pdf'
            subprocess.run(
                [args.browser, '--headless', '--disable-gpu', '--disable-background-networking',
                 '--no-pdf-header-footer', f'--user-data-dir={temp / "chromium"}',
                 f'--print-to-pdf={rendered}', page.as_uri()],
                capture_output=True, check=True, timeout=40,
            )
            rendered.replace(destination)
            print(destination.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    main()
